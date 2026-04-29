# Shim module to organize chat-related models under models/chat_models.py
# For backward compatibility, re-export existing models from backend.app.models
from backend.app.models import ChatRequest, ChatResponse, Message, MessageContent

__all__ = [
    "ChatRequest",
    "ChatResponse",
    "Message",
    "MessageContent",
]
