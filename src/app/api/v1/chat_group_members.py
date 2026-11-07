from fastapi import APIRouter, Body, Depends

from app.crud import (
    ObjectSession,
    chat_group_crud,
    chat_relationships_crud,
    invitation_crud,
    role_crud,
)
from app.deps.auth import auth_user
from app.deps.chat import get_chat_user
from app.deps.role import get_request_role
from app.deps.session import get_object_session
from app.exc.chat import (
    ChatNotFound,
    ChatRelationAlreadyCreated,
    InvitationAlreadyCreated,
    InvitationNotFound,
    OwnerCannotLeaveGroup,
)
from app.exc.role import RoleNotFound
from app.models import ChatRelationships, User
from app.schemas.chat_group import AcceptJoin
from app.schemas.success import Success

router = APIRouter(prefix="/chat/group/members", tags=["Chat-group-members"])


@router.post("/join", response_model=Success)
async def join_user(
    user: User = Depends(auth_user),
    chat_id: int = Body(embed=True),
    session: ObjectSession = Depends(get_object_session),
) -> Success:
    chat_relationships = await chat_relationships_crud.get_one(
        session,
        chat_id=chat_id,
        user_id=user.id,
    )
    chat = await chat_group_crud.get_one(session, id=chat_id)

    if chat is None:
        raise ChatNotFound()
    if chat_relationships is not None:
        raise ChatRelationAlreadyCreated()
    if chat.type == "private":
        result = await invitation_crud.add_on_conflict_do_nothing(
            session, "unique_invitation", chat_id=chat_id, user_id=user.id
        )
        if not result:
            raise InvitationAlreadyCreated()
    else:
        await chat_relationships_crud.add(session, chat_id=chat_id, user_id=user.id, is_owner=False)

    return Success(success=True)


@router.post("/{chat_id}/accept-join", response_model=Success)
async def accept_join(
    relation: ChatRelationships = Depends(get_chat_user),
    accept_join: AcceptJoin = Body(),
    session: ObjectSession = Depends(get_object_session),
) -> Success:
    await get_request_role(session, relation, can_accept_join=True)

    invitation = await invitation_crud.get_one(
        session, id=accept_join.invitation_id, chat_id=relation.chat_id
    )
    if invitation is None:
        raise InvitationNotFound()

    if accept_join.role_id is None:
        role = await role_crud.get_one(session, is_default=True, chat_id=relation.chat_id)
    else:
        role = await role_crud.get_one(session, id=accept_join.role_id, chat_id=relation.chat_id)
    if role is None:
        raise RoleNotFound()

    await chat_relationships_crud.add(
        session,
        chat_id=relation.chat_id,
        user_id=invitation.user_id,
        role_id=role.id,
    )
    await invitation_crud.delete(session, id=invitation.id)
    return Success(success=True)


@router.post("/{chat_id}/ban", response_model=Success)
async def ban_members(
    user_id: int = Body(embed=True),
    relation: ChatRelationships = Depends(get_chat_user),
    session: ObjectSession = Depends(get_object_session),
) -> Success:
    await get_request_role(session, relation, can_ban_members=True)

    await chat_relationships_crud.ban(session, user_id=user_id, chat_id=relation.chat_id)
    return Success(success=True)


@router.post("/{chat_id}/kick", response_model=Success)
async def kick_members(
    user_id: int = Body(embed=True),
    relation: ChatRelationships = Depends(get_chat_user),
    session: ObjectSession = Depends(get_object_session),
) -> Success:
    await get_request_role(session, relation, can_kick_members=True)

    await chat_relationships_crud.kick(session, user_id=user_id, chat_id=relation.chat_id)
    return Success(success=True)


@router.post("/{chat_id}/leave", response_model=Success)
async def leave(
    relation: ChatRelationships = Depends(get_chat_user),
    session: ObjectSession = Depends(get_object_session),
) -> Success:
    if relation.is_owner:
        raise OwnerCannotLeaveGroup()
    await chat_relationships_crud.delete(session, id=relation.id)
    return Success(success=True)
