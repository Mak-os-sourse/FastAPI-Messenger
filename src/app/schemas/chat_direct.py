from pydantic import BaseModel


class ChatDirect(BaseModel):
    id: int
    user_id_one: int
    user_id_two: int


class ChatDirectResponse(ChatDirect): ...


class ChatDirectQuery(BaseModel):
    id: int | None = None
    user_id_one: int | None = None
    user_id_two: int | None = None


class ChatDirectSearchQuery(BaseModel): ...


class CreateDirectChat(BaseModel):
    companion_id: int
