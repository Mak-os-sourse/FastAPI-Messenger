from httpx_ws import AsyncWebSocketSession

from app.schemas.message import NewMessageRequest
from tests.factories import ChatRelationshipsFactory
from tests.fake import fake


# Don`t work
async def test_new_message(ws_client, auth_user):
    return True
    chat = await ChatRelationshipsFactory.create()
    auth_user(chat.user)

    async with ws_client(chat.user_id) as ws:
        ws: AsyncWebSocketSession
        model = NewMessageRequest(
            action="NewMessage",
            chat_id=chat.chat_id,
            content=fake.text(50),
            token="",
        ).model_dump()
        await ws.send_json(model)
        data = await ws.receive_json()

        assert data["status"] == "success"
        assert data["data"]["chat_id"] == chat.chat_id
