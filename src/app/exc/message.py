from collections.abc import Mapping

from fastapi import HTTPException, status


class MessageNotFound(HTTPException):
    def __init__(self, headers: Mapping[str, str] | None = None) -> None:
        super().__init__(status.HTTP_404_NOT_FOUND, "Message not found", headers)


class ReactionNotFound(HTTPException):
    def __init__(self, headers: Mapping[str, str] | None = None) -> None:
        super().__init__(status.HTTP_404_NOT_FOUND, "Reaction not found", headers)


class ReactionAlreadyExists(HTTPException):
    def __init__(self, headers: Mapping[str, str] | None = None) -> None:
        super().__init__(status.HTTP_409_CONFLICT, "Reaction already exists", headers)
