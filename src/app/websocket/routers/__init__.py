from app.websocket.routers.messenger import router as message_router
from app.websocket.tools import WSRouter

router = WSRouter()

router.include_routers(message_router)
