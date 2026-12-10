import re

from pydantic import BaseModel, Field, field_validator

EMOJI_BASE = (
    r"[\U0001f300-\U0001f5ff"
    r"\U0001f600-\U0001f64f"
    r"\U0001f680-\U0001f6ff"
    r"\U0001f700-\U0001f77f"
    r"\U0001f780-\U0001f7ff"
    r"\U0001f900-\U0001f9ff"
    r"\U0001fa70-\U0001faff"
    r"\u2600-\u26ff"
    r"\u2700-\u27bf"
    r"\u2b00-\u2bff]"
)
EMOJI_SKIN = r"[\U0001f3fb-\U0001f3ff]"
EMOJI_PATTERN = re.compile(
    r"(?:"
    r"[\U0001f1e6-\U0001f1ff]{2}"
    r"|[0-9#*]\ufe0f?\u20e3"
    r"|" + EMOJI_BASE + r"\ufe0f?(?:" + EMOJI_SKIN + r")?"
    r"(?:\u200d" + EMOJI_BASE + r"\ufe0f?(?:" + EMOJI_SKIN + r")?)*"
    r")"
)


class ReactionCreate(BaseModel):
    reaction: str = Field(min_length=1, max_length=32)

    @field_validator("reaction")
    @classmethod
    def validate_reaction(cls, value: str) -> str:
        if not EMOJI_PATTERN.fullmatch(value):
            raise ValueError("Reaction must be a single emoji")
        return value


class ReactionResponse(BaseModel):
    id: int
    message_id: int
    user_id: int
    reaction: str


class MediaRelationResponse(BaseModel):
    id: int
    message_id: int
    url: str


class Message(BaseModel):
    id: int
    chat_id: int
    user_id: int
    content: str
    create_at: int
    reactions: list[ReactionResponse] = Field(default_factory=list)
    media_relation: list[MediaRelationResponse] = Field(default_factory=list)


class MessageResponse(Message): ...


class MessageQuery(BaseModel):
    id: int | None = None
    user_id: int | None = None
    content: str | None = None
    create_at: int | None = None


class MessageSearchQuery(BaseModel):
    content: str | None = None


class NewMessage(BaseModel):
    content: str


class UpdateMessage(BaseModel):
    content: str
