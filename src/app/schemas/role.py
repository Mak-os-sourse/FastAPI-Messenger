from pydantic import BaseModel, Field

from app.schemas.base import NullType, UpdateData


class RoleBase(BaseModel):
    name: str = Field(min_length=1, max_length=30)
    is_default: bool = False
    can_accept_join: bool = False
    can_kick_members: bool = False
    can_ban_members: bool = False
    can_change_group: bool = False
    can_manage_message: bool = False
    can_manage_role: bool = False
    can_send_message: bool = False
    can_send_media: bool = False
    can_send_react: bool = False


class CreateRole(RoleBase): ...


class UpdateRole(UpdateData):
    name: str | NullType = Field(default=NullType(), min_length=1, max_length=30)
    is_default: bool | NullType = NullType()
    can_accept_join: bool | NullType = NullType()
    can_kick_members: bool | NullType = NullType()
    can_ban_members: bool | NullType = NullType()
    can_change_group: bool | NullType = NullType()
    can_manage_message: bool | NullType = NullType()
    can_manage_role: bool | NullType = NullType()
    can_send_message: bool | NullType = NullType()
    can_send_media: bool | NullType = NullType()
    can_send_react: bool | NullType = NullType()


class RoleResponse(RoleBase):
    id: int
    chat_id: int
