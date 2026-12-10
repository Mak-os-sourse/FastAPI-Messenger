from pydantic import BaseModel


class ChatRelationResponse(BaseModel):
    id: int
    chat_id: int
    user_id: int
    role_id: int | None
    is_owner: bool
    is_banned: bool


class ChatRelationQuery(BaseModel):
    id: int | None = None
    user_id: int | None = None
    role_id: int | None = None
    is_owner: bool | None = None
    is_banned: bool | None = None


class ChatRelationSearchQuery(BaseModel): ...
