from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class NotificationAction(StrEnum):
    NEW_MESSAGE = "NewMessage"
    UPDATE_MESSAGE = "UpdateMessage"
    DELETE_MESSAGE = "DeleteMessage"
    NEW_REACTION = "NewReaction"
    DELETE_REACTION = "DeleteReaction"


class NotificationMessage(BaseModel):
    action: str
    data: dict[str, Any] = Field(default_factory=dict)


class WebSocketNotificationResponse(BaseModel):
    action: str
    message: str | None = None
    data: dict[str, Any] = Field(default_factory=dict)
