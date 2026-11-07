import pyotp
from httpx import AsyncClient
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.settings import settings
from app.services.security import hash_lib, token, totp
from tests.factories import UserFactory
from tests.fake import fake


async def test_update_token(client: AsyncClient):
    user = await UserFactory.create()
    access, refresh = token.create_tokens(id=user.id, username=user.username, email=user.email)

    res = await client.post(
        "auth/update-token",
        headers={"Authorization": f"Bearer {access}"},
        cookies={"token": refresh},
    )

    result = res.json()

    assert res.status_code == 200
    assert result["access_token"]
    assert res.cookies.get("token")


async def test_update_token_fail_blacklist(redis: Redis, client: AsyncClient):
    user = await UserFactory.create()
    access, refresh = token.create_tokens(id=user.id, username=user.username, email=user.email)
    access_key = f"{settings.redis.namespace}:token-blacklist:{access}:access"
    await redis.set(access_key, 1)

    res = await client.post(
        "auth/update-token",
        headers={"Authorization": f"Bearer {access}"},
        cookies={"token": refresh},
    )

    assert res.status_code == 401


async def test_update_token_error_token(client: AsyncClient):
    user = await UserFactory.create()
    _, refresh = token.create_tokens(id=user.id, username=user.username, email=user.email)

    res = await client.post(
        "auth/update-token",
        headers={"Authorization": "Bearer w5a234fa"},
        cookies={"token": refresh},
    )

    assert res.status_code == 401


async def test_regist_user_error_user_is_exists(client: AsyncClient):
    user = await UserFactory.create()
    username = user.username
    res = await client.post(
        "auth/regist",
        json={
            "username": username,
            "name": fake.name(),
            "email": fake.email(),
            "description": fake.text(50),
            "password": fake.password(),
        },
    )

    assert res.status_code == 409


async def test_regist_user(client: AsyncClient):
    username, password = fake.user_name(), fake.password()
    res = await client.post(
        "auth/regist",
        json={
            "username": username,
            "name": fake.name(),
            "email": fake.email(),
            "description": fake.text(50),
            "password": password,
        },
    )

    result = res.json()

    assert res.status_code == 200
    assert result["access_token"]
    assert res.cookies.get("token")


async def test_login_user_disable_2fa(client: AsyncClient):
    password = fake.password()
    username = fake.user_name()

    await UserFactory.create(type_auth=None, username=username, password=hash_lib.hash(password))

    res = await client.post(
        "auth/login",
        json={
            "username": username,
            "password": password,
        },
    )

    result = res.json()

    assert res.status_code == 200
    assert result["access_token"]
    assert res.cookies.get("token")


async def test_login_user_enable_2fa(client: AsyncClient):
    password = fake.password()
    username = fake.user_name()

    user = await UserFactory.create(
        type_auth="email",
        username=username,
        password=hash_lib.hash(password),
    )

    res = await client.post(
        "auth/login",
        json={
            "username": username,
            "password": password,
        },
    )

    result = res.json()

    assert res.status_code == 200
    assert result["user_id"] == user.id
    assert result["access_token"] is None
    assert result["type_auth"] is not None


async def test_login_user_error_user_not_found(client: AsyncClient):
    res = await client.post(
        "auth/login",
        json={
            "username": fake.user_name(),
            "password": fake.password(),
        },
    )

    assert res.status_code == 401


async def test_login_user_error_fail_password(client: AsyncClient):
    password = fake.password()
    username = fake.user_name()

    user = await UserFactory.create(
        type_auth="email",
        username=username,
        password=hash_lib.hash(password),
    )

    res = await client.post(
        "auth/login",
        json={
            "username": user.username,
            "password": fake.password(),
        },
    )

    assert res.status_code == 401


async def test_verify_gen_code(redis: Redis, client: AsyncClient):
    user = await UserFactory.create()

    res = await client.post(
        "auth/verify-code/gen",
        params={
            "user_id": user.id,
        },
    )

    result = res.json()

    assert res.status_code == 200
    assert result["send_code"]
    assert await redis.keys()


async def test_verify_code(redis: Redis, client: AsyncClient):
    user = await UserFactory.create()

    code = "357659"
    key = f"{settings.redis.namespace}:verify-code:user:{user.id}:id"
    await redis.set(key, code)

    res = await client.post(
        "auth/verify-code/verify",
        json={"code": code},
        params={"user_id": user.id},
    )

    result = res.json()

    assert res.status_code == 200
    assert result["access_token"]
    assert res.cookies.get("token")


async def test_verify_code_error_invalid_code(redis: Redis, client: AsyncClient):
    user = await UserFactory.create()

    code = "357659"
    key = f"{settings.redis.namespace}:verify-code:user:{user.id}:id"
    await redis.set(key, code)

    res = await client.post(
        "auth/verify-code/verify",
        json={"code": "412657"},
        params={"user_id": user.id},
    )

    assert res.status_code == 401


async def test_gen_qecode(client: AsyncClient, auth_user):
    user = await UserFactory.create(type_auth="totp")
    auth_user(user)

    res = await client.post("auth/otp/gen-qrcode", params={"user_id": user.id})

    assert res.status_code == 200
    assert res.content


async def test_gen_qecode_error_not_enable_2fa(client: AsyncClient, auth_user):
    user = await UserFactory.create()
    auth_user(user)

    res = await client.post("auth/otp/gen-qrcode", params={"user_id": user.id})

    assert res.status_code == 409
    assert res.content


async def test_otp_gen(client: AsyncClient, auth_user):
    user = await UserFactory.create(type_auth="totp")
    auth_user(user)

    res = await client.post("auth/otp/gen", params={"user_id": user.id})

    assert res.status_code == 200
    assert res.json()["secret_key"]


async def test_otp_gen_error_not_enable_2fa(client: AsyncClient, auth_user):
    user = await UserFactory.create()
    auth_user(user)

    res = await client.post("auth/otp/gen", params={"user_id": user.id})

    assert res.status_code == 409


async def test_verify_otp(client: AsyncClient, auth_user):
    user = await UserFactory.create(type_auth="totp", secret_key=totp.gen_secret_key())
    code = pyotp.TOTP(user.secret_key).now()
    auth_user(user)

    res = await client.post("auth/otp/verify", json={"code": code}, params={"user_id": user.id})

    result = res.json()

    assert res.status_code == 200
    assert result["access_token"]
    assert res.cookies.get("token")


async def test_logout(redis: Redis, client: AsyncClient):
    user = await UserFactory.create()
    access, refresh = token.create_tokens(id=user.id, username=user.username, email=user.email)

    res = await client.post(
        "auth/logout",
        headers={"Authorization": f"Bearer {access}"},
        cookies={"token": refresh},
    )

    result = res.json()

    assert res.status_code == 200
    assert result["success"]
    assert not res.cookies.get("token")
    assert len(await redis.keys()) == 2


async def test_update_token_refresh_blacklisted(redis: Redis, client: AsyncClient):
    user = await UserFactory.create()
    access, refresh = token.create_tokens(id=user.id, username=user.username, email=user.email)
    refresh_key = f"{settings.redis.namespace}:token-blacklist:{refresh}:refresh"
    await redis.set(refresh_key, 1)

    res = await client.post(
        "auth/update-token",
        headers={"Authorization": f"Bearer {access}"},
        cookies={"token": refresh},
    )

    assert res.status_code == 401


async def test_update_token_user_mismatch(client: AsyncClient):
    first = await UserFactory.create()
    second = await UserFactory.create()
    access, _ = token.create_tokens(
        id=first.id,
        username=first.username,
        email=first.email,
    )
    _, refresh = token.create_tokens(
        id=second.id,
        username=second.username,
        email=second.email,
    )

    res = await client.post(
        "auth/update-token",
        headers={"Authorization": f"Bearer {access}"},
        cookies={"token": refresh},
    )

    assert res.status_code == 401


async def test_update_token_deleted_user(session: AsyncSession, client: AsyncClient):
    user = await UserFactory.create()
    access, refresh = token.create_tokens(id=user.id, username=user.username, email=user.email)
    await session.delete(user)
    await session.flush()

    res = await client.post(
        "auth/update-token",
        headers={"Authorization": f"Bearer {access}"},
        cookies={"token": refresh},
    )

    assert res.status_code == 401


async def test_login_user_totp(client: AsyncClient):
    password = fake.password()
    username = fake.user_name()

    user = await UserFactory.create(
        type_auth="totp",
        username=username,
        password=hash_lib.hash(password),
    )

    res = await client.post(
        "auth/login",
        json={"username": username, "password": password},
    )

    result = res.json()

    assert res.status_code == 200
    assert result["user_id"] == user.id
    assert result["access_token"] is None
    assert result["type_auth"] == "totp"


async def test_verify_gen_code_not_enabled(client: AsyncClient):
    user = await UserFactory.create(type_auth=None)

    res = await client.post(
        "auth/verify-code/gen",
        params={"user_id": user.id},
    )

    assert res.status_code == 409


async def test_verify_gen_code_user_not_found(client: AsyncClient):
    res = await client.post(
        "auth/verify-code/gen",
        params={"user_id": 999_999},
    )

    assert res.status_code == 404


async def test_verify_code_not_enabled(client: AsyncClient):
    user = await UserFactory.create(type_auth=None)

    res = await client.post(
        "auth/verify-code/verify",
        params={"user_id": user.id},
        json={"code": "123456"},
    )

    assert res.status_code == 409


async def test_verify_code_user_not_found(client: AsyncClient):
    res = await client.post(
        "auth/verify-code/verify",
        params={"user_id": 999_999},
        json={"code": "123456"},
    )

    assert res.status_code == 404


async def test_otp_verify_invalid_code(client: AsyncClient):
    user = await UserFactory.create(type_auth="totp", secret_key=totp.gen_secret_key())

    res = await client.post(
        "auth/otp/verify",
        params={"user_id": user.id},
        json={"code": "000000"},
    )

    assert res.status_code == 401


async def test_logout_user_mismatch(client: AsyncClient):
    first = await UserFactory.create()
    second = await UserFactory.create()
    access, _ = token.create_tokens(
        id=first.id,
        username=first.username,
        email=first.email,
    )
    _, refresh = token.create_tokens(
        id=second.id,
        username=second.username,
        email=second.email,
    )

    res = await client.post(
        "auth/logout",
        headers={"Authorization": f"Bearer {access}"},
        cookies={"token": refresh},
    )

    assert res.status_code == 401
