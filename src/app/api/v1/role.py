from fastapi import APIRouter, Body, Depends

from app.crud import ObjectSession, chat_relationships_crud, role_crud
from app.deps.chat import get_chat_user
from app.deps.info_view import ChatInfoView
from app.deps.role import get_chat_role_manager, get_managed_role
from app.deps.session import get_object_session
from app.exc.role import (
    DefaultRoleDeleteForbidden,
    RoleAlreadyExists,
    RoleInUse,
)
from app.models import ChatRelationships, Role
from app.schemas.role import (
    CreateRole,
    RoleQuery,
    RoleResponse,
    RoleSearchQuery,
    UpdateRole,
)
from app.schemas.success import Success

router = APIRouter(prefix="/chat/group/{chat_id}/role", tags=["Role"])

info_view = ChatInfoView(
    prefix="",
    object_crud=role_crud,
    get_query_model=RoleQuery,
    search_query_model=RoleSearchQuery,
    response_model=RoleResponse,
    dependencies=[Depends(get_chat_user)],
)
router.include_router(info_view.create())


@router.post("/add", response_model=RoleResponse)
async def add_role(
    data: CreateRole = Body(),
    relation: ChatRelationships = Depends(get_chat_role_manager),
    session: ObjectSession = Depends(get_object_session),
) -> RoleResponse:
    role = await role_crud.add_on_conflict_do_nothing(
        session,
        "unique_role",
        chat_id=relation.chat_id,
        **data.model_dump(),
    )
    if role is None:
        raise RoleAlreadyExists()

    if data.is_default:
        await role_crud.clear_default(session, relation.chat_id, exclude_id=role.id)

    return RoleResponse(**role.model_dump())


@router.patch("/{role_id}/update", response_model=RoleResponse)
async def update_role(
    data: UpdateRole = Body(),
    role: Role = Depends(get_managed_role),
    session: ObjectSession = Depends(get_object_session),
) -> RoleResponse:
    values = data.model_dump(exclude_none=True)

    name = values.get("name")
    if name is not None:
        existing = await role_crud.get_one(
            session,
            chat_id=role.chat_id,
            name=name,
        )
        if existing is not None and existing.id != role.id:
            raise RoleAlreadyExists()

    if values.get("is_default") is True:
        await role_crud.clear_default(session, role.chat_id, exclude_id=role.id)

    result = await role_crud.update(session, id=role.id, **values)
    return RoleResponse(**result.model_dump())


@router.delete("/{role_id}/delete", response_model=Success)
async def delete_role(
    role: Role = Depends(get_managed_role),
    session: ObjectSession = Depends(get_object_session),
) -> Success:
    if role.is_default:
        raise DefaultRoleDeleteForbidden()

    if await chat_relationships_crud.role_is_used(session, role.id):
        raise RoleInUse()

    await role_crud.delete(session, id=role.id)
    return Success(success=True)
