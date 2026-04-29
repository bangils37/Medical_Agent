from fastapi import APIRouter

from backend.app.models import ChatRequest
from backend.app.routers.versioned_chat import versioned_chat_endpoint

router = APIRouter()


@router.post("/chat")
async def chat_endpoint(chat_request: ChatRequest):
    """Proxy to the versioned chat endpoint with default settings.
    This keeps a single source of truth for chat behavior.
    """
    return await versioned_chat_endpoint(chat_request, version="v1", chat_type="voice")