from typing import Any, Literal

from pydantic import BaseModel, Field


class RoomSignal(BaseModel):
    action: Literal["Offer", "Answer", "Candidate", "UserLeft"]
    data: dict[str, Any] = Field(default_factory=dict)
