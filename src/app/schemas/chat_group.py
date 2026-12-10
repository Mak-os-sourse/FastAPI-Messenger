from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.base import NullType, UpdateData


class ChatGroup(BaseModel):
    id: int
    type: Literal["public", "private"]
    name: str = Field(max_length=30)
    description: str | None = Field(max_length=50)
    image: str | None = None


class ChatGroupResponse(ChatGroup): ...


class ChatGroupQuery(BaseModel):
    id: int | None = None
    type: Literal["public", "private"] | None = None
    name: str | None = None
    description: str | None = None


class ChatGroupSearchQuery(BaseModel):
    name: str | None = None
    description: str | None = None


class CreateGroupChat(BaseModel):
    type: Literal["public", "private"]
    name: str = Field(max_length=30)
    description: str | None = Field(default=None, max_length=50)


class UpdateChat(UpdateData):
    name: str | NullType = Field(default=NullType(), max_length=30)
    description: str | NullType = Field(default=NullType(), max_length=50)


class AcceptJoin(BaseModel):
    invitation_id: int
    role_id: int | None = None
