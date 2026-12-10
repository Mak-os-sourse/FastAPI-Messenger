import asyncio

from app.services.security import token
from tests.factories import UserFactory


async def test_room_offer_is_broadcast_to_other_participant(
    ws_client,
    client,
    auth_user,
) -> None:
    user = await UserFactory.create()
    companion = await UserFactory.create()
    _, first_access = token.create_tokens(id=user.id, username=user.username, email=user.email)
    _, second_access = token.create_tokens(
        id=companion.id,
        username=companion.username,
        email=companion.email,
    )
    auth_user(user)

    created = await client.post(
        "/chat/direct/create",
        json={"companion_id": companion.id},
    )
    chat_id = created.json()["id"]

    async with (
        ws_client(user.id, first_access, path=f"/room/{chat_id}") as first,
        ws_client(companion.id, second_access, path=f"/room/{chat_id}") as second,
    ):
        await asyncio.sleep(0.1)
        await first.send_json({"action": "Offer", "data": {"sdp": "offer"}})
        data = await asyncio.wait_for(second.receive_json(), timeout=1)

    assert data["action"] == "Offer"
    assert data["data"] == {"sdp": "offer"}
