from fastapi import APIRouter, Body, Cookie, Depends, Response
from fastapi.security import HTTPAuthorizationCredentials
from jwt import PyJWTError
from numpy import random
from redis.asyncio import Redis

from app.core.cache import cache
from app.core.settings import settings
from app.crud import ObjectSession, user_crud
from app.deps.auth import auth_user, security
from app.deps.session import get_object_session
from app.deps.user import get_user
from app.exc.auth import (
    ErrorGenCode,
    InvalidToken,
    InvalidVerifyCode,
    NotEnable2FA,
    Unauthorized,
)
from app.exc.user import UserAlreadyExists
from app.models import User
from app.schemas.auth import (
    CreateUser,
    JwtToken,
    LoginUser,
    LoginUserResponse,
    OtpCode,
    VerifyCode,
    VerifyCodeResponse,
)
from app.schemas.success import Success
from app.services.security import black_list, hash_lib, token, totp
from app.tasks.email import send_verify_code

router = APIRouter(prefix="/auth", tags=["User"])


@router.post("/update-token", response_model=JwtToken)
async def update_token(
    response: Response,
    refresh: str = Cookie(alias="token"),
    redis: Redis = Depends(cache.get_redis),
    session: ObjectSession = Depends(get_object_session),
    access: HTTPAuthorizationCredentials = Depends(security),
) -> JwtToken:
    try:
        refresh_data = token.decode(refresh)
        access_data = token.decode(access.credentials, verify_exp=False)
        access_key, refresh_key = await black_list.get(
            redis,
            access=access.credentials,
            refresh=refresh,
        )

        if access_key is not None or refresh_key is not None:
            raise InvalidToken()
        if not refresh_data and not access_data:
            raise InvalidToken()
        if refresh_data["id"] != access_data["id"]:
            raise InvalidToken()

        user = await user_crud.get_one(session, id=refresh_data["id"])
        if user is None:
            raise InvalidToken()

        await black_list.set(redis, refresh=refresh)

        refresh_result, access_result = token.create_tokens(
            id=user.id,
            username=user.username,
            email=user.email,
        )
        response.set_cookie("token", refresh_result, httponly=True)

        return JwtToken(access_token=access_result)
    except PyJWTError as e:
        raise InvalidToken from e


@router.post("/regist", response_model=JwtToken)
async def regist_user(
    response: Response,
    user_data: CreateUser = Body(),
    session: ObjectSession = Depends(get_object_session),
) -> JwtToken:
    user = await user_crud.get_one(session, username=user_data.username)
    if user is not None:
        raise UserAlreadyExists()

    password = hash_lib.hash(user_data.password)

    user = await user_crud.add(
        session,
        username=user_data.username,
        name=user_data.name,
        email=user_data.email,
        password=password,
        description=user_data.description,
    )

    refresh, access = token.create_tokens(id=user.id, username=user.username, email=user.email)
    response.set_cookie("token", refresh, httponly=True)

    return JwtToken(access_token=access)


@router.post("/login", response_model=LoginUserResponse)
async def login_user(
    response: Response,
    user_data: LoginUser = Body(),
    session: ObjectSession = Depends(get_object_session),
) -> LoginUserResponse:
    user = await user_crud.get_one(session, username=user_data.username)
    if user is None:
        raise Unauthorized()

    if hash_lib.verify(user_data.password, user.password):
        if user.type_auth is not None:
            return LoginUserResponse(user_id=user.id, type_auth=user.type_auth)
        refresh, access = token.create_tokens(
            id=user.id,
            username=user.username,
            email=user.email,
        )
        response.set_cookie("token", refresh, httponly=True)

        return LoginUserResponse(user_id=user.id, access_token=access, type_auth=None)
    raise Unauthorized


@router.post("/verify-code/gen", response_model=VerifyCodeResponse)
async def gen_code(
    user: User = Depends(get_user),
    redis: Redis = Depends(cache.get_redis),
) -> VerifyCodeResponse:
    if user.type_auth != "email":
        raise NotEnable2FA()

    for _ in range(1000):
        code = str(random.randint(100000, 999999))
        key = f"{settings.redis.namespace}:verify-code:user:{user.id}:id"

        if (await redis.get(key)) is None:
            await redis.set(key, code, ex=settings.verify_code.interval)
            await send_verify_code.kiq(code=code, to=user.email)
            return VerifyCodeResponse(send_code=True)
    raise ErrorGenCode()


@router.post("/verify-code/verify", response_model=JwtToken)
async def code_verify(
    response: Response,
    verify_code: VerifyCode = Body(),
    user: User = Depends(get_user),
    redis: Redis = Depends(cache.get_redis),
) -> JwtToken:
    if user.type_auth != "email":
        raise NotEnable2FA()

    key = f"{settings.redis.namespace}:verify-code:user:{user.id}:id"
    code = await redis.get(key)

    if code and code == verify_code.code:
        refresh, access = token.create_tokens(id=user.id, username=user.username, email=user.email)
        response.set_cookie("token", refresh, httponly=True)
        await redis.delete(key)
        return JwtToken(access_token=access)
    raise InvalidVerifyCode()


@router.post("/otp/gen-qrcode")
async def gen_qrcode(
    user: User = Depends(auth_user),
    session: ObjectSession = Depends(get_object_session),
) -> Response:
    if user.type_auth == "totp":
        if not user.secret_key:
            user = await user_crud.update(session, user.id, secret_key=totp.gen_secret_key())
        qrcode = totp.gen_qrcode(user.secret_key, user.username)
        return Response(qrcode, media_type="image/jpeg")
    raise NotEnable2FA()


@router.post("/otp/gen")
async def otp_gen(
    user: User = Depends(auth_user),
    session: ObjectSession = Depends(get_object_session),
) -> OtpCode:
    if user.type_auth == "totp":
        if not user.secret_key:
            user = await user_crud.update(session, user.id, secret_key=totp.gen_secret_key())
        return OtpCode(secret_key=user.secret_key)
    raise NotEnable2FA()


@router.post("/otp/verify", response_model=JwtToken)
async def otp_verify(
    response: Response,
    verify_code: VerifyCode = Body(),
    user: User = Depends(get_user),
) -> JwtToken:
    if user.type_auth != "totp":
        raise NotEnable2FA()

    if totp.verify(verify_code.code, user.secret_key):
        refresh, access = token.create_tokens(id=user.id, username=user.username, email=user.email)
        response.set_cookie("token", refresh, httponly=True)

        return JwtToken(access_token=access)
    raise InvalidVerifyCode()


@router.post("/logout", response_model=Success)
async def logout(
    response: Response,
    refresh: str = Cookie(alias="token"),
    redis: Redis = Depends(cache.get_redis),
    access: HTTPAuthorizationCredentials = Depends(security),
) -> Success:
    try:
        refresh_data = token.decode(refresh)
        access_data = token.decode(access.credentials)

        if refresh_data["id"] != access_data["id"]:
            raise InvalidToken()

        await black_list.set(redis, access=access.credentials, refresh=refresh)
        response.delete_cookie("token")
        return Success(success=True)
    except PyJWTError as e:
        raise InvalidToken() from e
