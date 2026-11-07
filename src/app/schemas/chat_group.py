from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.base import NullType, UpdateData


class ChatGroup(BaseModel):
    id: int
    type: Literal["public", "private"]
    name: str = Field(max_length=30)
    description: str | None = Field(max_length=50)
    admin_only: bool


class ChatGroupResponse(ChatGroup): ...


class CreateGroupChat(BaseModel):
    type: Literal["public", "private"]
    name: str = Field(max_length=30)
    description: str | None = Field(default=None, max_length=50)
    admin_only: bool


class UpdateChat(UpdateData):
    name: str | NullType = Field(default=NullType(), max_length=30)
    description: str | NullType = Field(default=NullType(), max_length=50)
    admin_only: bool | NullType = NullType()


class AcceptJoin(BaseModel):
    invitation_id: int
    role_id: int | None = None
