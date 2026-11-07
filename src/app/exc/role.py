from collections.abc import Mapping

from fastapi import HTTPException, status


class UserNotRoleManagerInChat(HTTPException):
    def __init__(self, headers: Mapping[str, str] | None = None) -> None:
        super().__init__(status.HTTP_403_FORBIDDEN, "User cannot manage roles in chat", headers)


class RoleNotFound(HTTPException):
    def __init__(self, headers: Mapping[str, str] | None = None) -> None:
        super().__init__(status.HTTP_404_NOT_FOUND, "Role not found", headers)


class RoleAlreadyExists(HTTPException):
    def __init__(self, headers: Mapping[str, str] | None = None) -> None:
        super().__init__(status.HTTP_409_CONFLICT, "Role already exists", headers)


class RoleInUse(HTTPException):
    def __init__(self, headers: Mapping[str, str] | None = None) -> None:
        super().__init__(status.HTTP_409_CONFLICT, "Role is assigned to chat members", headers)


class DefaultRoleDeleteForbidden(HTTPException):
    def __init__(self, headers: Mapping[str, str] | None = None) -> None:
        super().__init__(status.HTTP_409_CONFLICT, "Default role cannot be deleted", headers)
