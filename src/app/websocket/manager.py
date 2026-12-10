from collections import defaultdict
from typing import Any

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        self.active_connections: dict[int, list[WebSocket]] = defaultdict(list)

    async def connect(self, user_id: int, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections[user_id].append(websocket)

    def disconnect(self, user_id: int, websocket: WebSocket) -> None:
        connections = self.active_connections[user_id]

        if websocket in connections:
            connections.remove(websocket)

        if not connections:
            self.active_connections.pop(user_id, None)

    async def send_message(self, user_id: int, data: str) -> None:
        for websocket in self.active_connections.get(user_id, []):
            await websocket.send_text(data)

    async def broadcast(self, data: str) -> None:
        for connections in self.active_connections.values():
            for websocket in connections:
                await websocket.send_text(data)


class RootManager:
    def __init__(self) -> None:
        self.rooms: dict[int, dict[int, WebSocket]] = defaultdict(dict)

    async def connect(self, chat_id: int, user_id: int, websocket: WebSocket) -> None:
        await websocket.accept()
        self.rooms[chat_id][user_id] = websocket

    def disconnect(self, chat_id: int, user_id: int, websocket: WebSocket) -> None:
        users = self.rooms.get(chat_id)
        if not users:
            return
        if users.get(user_id) is websocket:
            users.pop(user_id, None)
        if not users:
            self.rooms.pop(chat_id, None)

    async def send(
        self,
        chat_id: int,
        sender_id: int | None,
        data: dict[str, Any],
    ) -> None:
        for user_id, websocket in self.rooms[chat_id].items():
            if sender_id is not None and user_id == sender_id:
                continue
            await websocket.send_json(data)


manager = ConnectionManager()
root_manager = RootManager()
