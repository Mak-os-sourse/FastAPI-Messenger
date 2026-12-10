from pathlib import Path

from fastapi import APIRouter, Body, Depends, UploadFile

from app.core.settings import settings
from app.crud import ObjectSession, user_crud
from app.deps.auth import auth_user
from app.deps.file import get_image
from app.deps.info_view import InfoView
from app.deps.session import get_object_session
from app.models import User
from app.schemas.success import Success
from app.schemas.user import (
    SetUserData,
    UpdateUserData,
    UserQuery,
    UserResponse,
    UserSearchQuery,
)
from app.services.avatar_manager import avatar_manager

router = APIRouter(prefix="/user", tags=["User"])


info_view = InfoView(
    prefix="",
    object_crud=user_crud,
    get_query_model=UserQuery,
    search_query_model=UserSearchQuery,
    response_model=UserResponse,
)
router.include_router(info_view.create())


@router.get("/me", response_model=UserResponse)
async def get_me(user: User = Depends(auth_user)) -> UserResponse:
    return UserResponse(**user.model_dump())


@router.patch("/update", response_model=UserResponse)
async def update_data(
    user: User = Depends(auth_user),
    update_data: UpdateUserData = Body(),
    session: ObjectSession = Depends(get_object_session),
) -> UserResponse:
    data = update_data.model_dump()
    user = await user_crud.update(session, id=user.id, **data)
    return UserResponse(**user.model_dump())


@router.patch("/settings/set")
async def set_data(
    user: User = Depends(auth_user),
    set_data: SetUserData = Body(),
    session: ObjectSession = Depends(get_object_session),
) -> Success:
    data = set_data.model_dump()
    if data:
        await user_crud.update(session, id=user.id, **data)
    return Success(success=True)


@router.delete("/delete", response_model=Success)
async def delete_user(
    user: User = Depends(auth_user),
    session: ObjectSession = Depends(get_object_session),
) -> Success:
    await user_crud.delete(session, id=user.id)
    return Success(success=True)


@router.put("/avatar/update", response_model=Success)
async def update_avatar(
    user: User = Depends(auth_user),
    image: UploadFile = Depends(get_image),
    session: ObjectSession = Depends(get_object_session),
) -> Success:
    suffix = Path(image.filename or "base.png").suffix
    await avatar_manager.save(
        id=user.id,
        bucket=settings.s3.user_bucket,
        file=(await image.read()),
        input_format=suffix,
    )
    await user_crud.update(
        session,
        user.id,
        image=avatar_manager.get_url_file(id=user.id, bucket=settings.s3.user_bucket),
    )
    return Success(success=True)
