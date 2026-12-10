from collections.abc import Mapping

from fastapi import HTTPException, status


class ChatAlreadyCreated(HTTPException):
    def __init__(self, headers: Mapping[str, str] | None = None):
        super().__init__(status.HTTP_409_CONFLICT, "Chat already created", headers)


class ChatRelationAlreadyCreated(HTTPException):
    def __init__(self, headers: Mapping[str, str] | None = None):
        super().__init__(status.HTTP_409_CONFLICT, "Chat relation already created", headers)


class UserNoRights(HTTPException):
    def __init__(self, headers: Mapping[str, str] | None = None) -> None:
        super().__init__(status.HTTP_403_FORBIDDEN, "User no rights in chat", headers)


class UserBanned(HTTPException):
    def __init__(self, headers: Mapping[str, str] | None = None) -> None:
        super().__init__(status.HTTP_403_FORBIDDEN, "User is banned in chat", headers)


class UserNotInChat(HTTPException):
    def __init__(self, headers: Mapping[str, str] | None = None) -> None:
        super().__init__(status.HTTP_403_FORBIDDEN, "User not in chat", headers)


class OwnerCannotLeaveGroup(HTTPException):
    def __init__(self, headers: Mapping[str, str] | None = None) -> None:
        super().__init__(status.HTTP_403_FORBIDDEN, "Owner can`t leave the group", headers)


class OwnerCannotBeBanned(HTTPException):
    def __init__(self, headers: Mapping[str, str] | None = None) -> None:
        super().__init__(status.HTTP_403_FORBIDDEN, "Owner can`t be banned", headers)


class InvitationNotFound(HTTPException):
    def __init__(self, headers: Mapping[str, str] | None = None) -> None:
        super().__init__(status.HTTP_404_NOT_FOUND, "Invitation not found", headers)


class InvitationAlreadyCreated(HTTPException):
    def __init__(self, headers: Mapping[str, str] | None = None):
        super().__init__(status.HTTP_409_CONFLICT, "Invitation already created", headers)


class ChatNotFound(HTTPException):
    def __init__(self, headers: Mapping[str, str] | None = None) -> None:
        super().__init__(status.HTTP_404_NOT_FOUND, "Chat not found", headers)
