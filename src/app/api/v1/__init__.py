from fastapi import APIRouter

from app.api.v1.auth import router as auth
from app.api.v1.chat_direct import router as chat_direct
from app.api.v1.chat_group import router as chat_group
from app.api.v1.chat_group_members import router as chat_group_members
from app.api.v1.message import router as message
from app.api.v1.role import router as role
from app.api.v1.user import router as user

router = APIRouter()
router.include_router(auth)
router.include_router(user)
router.include_router(chat_direct)
router.include_router(chat_group)
router.include_router(role)
router.include_router(message)
router.include_router(chat_group_members)
