from factory import Sequence

from app.models import Role
from tests.factories.base import BaseFactory


class RoleFactory(BaseFactory[Role]):
    class Meta:
        model = Role

    name: str = Sequence(lambda n: f"role-{n}")
    chat_id: int
    is_default: bool = False
    can_accept_join: bool = False
    can_kick_members: bool = False
    can_ban_members: bool = False
    can_change_group: bool = False
    can_manage_message: bool = False
    can_manage_role: bool = False
    can_send_message: bool = False
    can_send_media: bool = False
    can_send_react: bool = False
