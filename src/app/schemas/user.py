from typing import Literal

from pydantic import BaseModel, EmailStr, Field

from app.schemas.base import NullType, UpdateData


class User(BaseModel):
    id: int
    username: str = Field(min_length=4, max_length=30)
    name: str = Field(min_length=4, max_length=30)
    email: EmailStr
    description: str | None = Field(max_length=50)
    password: str = Field(min_length=6, max_length=60)
    create_at: int
    image: str | None
    type_status: bool
    type_auth: Literal["email", "totp"] | None


class UserResponse(BaseModel):
    id: int
    username: str
    name: str
    description: str | None
    create_at: int
    image: str | None
    type_status: bool


class UserQuery(BaseModel):
    id: int | None = None
    username: str | None = None
    name: str | None = None
    description: str | None = None
    create_at: int | None = None
    image: str | None = None
    type_status: bool | None = None


class UserSearchQuery(BaseModel):
    username: str | None = None
    name: str | None = None
    description: str | None = None
    image: str | None = None


class UpdateUserData(UpdateData):
    name: str | NullType = Field(default=NullType(), min_length=4, max_length=30)
    description: str | NullType = Field(default=NullType(), max_length=50)


class SetUserData(UpdateData):
    type_auth: Literal["email", "totp"] | NullType | None = NullType()
    type_status: bool | NullType = NullType()
