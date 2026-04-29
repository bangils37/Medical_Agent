from typing import List, Dict, Optional

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

from backend.app.core.state import HouseholdState
from backend.app.models import Message


def build_initial_state(
    *,
    messages: List[Message],
    chat_request,
    current_app_user_id: Optional[str|int],
    medical_id: Optional[str|int],
    request_uuid: str,
    version: str,
    chat_type: str,
) -> HouseholdState:
    """
    Construct and return the HouseholdState for graph execution.
    
    Args:
        messages: Full list of Message objects (history + current message)
        chat_request: The original ChatRequest object
        current_app_user_id: Current user ID
        medical_id: Medical ID
        request_uuid: Unique request identifier
        version: API version
        chat_type: Chat type (text or voice)
    
    Returns:
        HouseholdState initialized with normalized content
    """
    
    def _normalize_content(content) -> str:
        """Normalize message content to string representation."""
        try:
            if isinstance(content, str):
                return content
            if isinstance(content, list):
                parts = []
                for item in content:
                    if isinstance(item, dict):
                        t = item.get("type")
                        if t == "text" and item.get("text"):
                            parts.append(item["text"])
                        elif t == "image_url":
                            parts.append("[image]")
                        elif t == "audio" or item.get("audio_data"):
                            parts.append("[audio]")
                s = " ".join(parts).strip()
                return s or "[non-text content]"
            if isinstance(content, dict):
                t = content.get("type")
                if t == "text":
                    return content.get("text", "")
                if t == "image_url":
                    return "[image]"
                if t == "audio" or content.get("audio_data"):
                    return "[audio]"
                return str(content)
            return str(content) if content is not None else ""
        except Exception:
            return "[unavailable]"
    
    # Extract current message (last one) for input
    current_message = messages[-1]
    
    # Process current message content - normalize to string
    processed_current_content = _normalize_content(current_message.content)
    
    # Build normalized ALL messages for graph context (entire conversation history)
    # Using LangChain Message objects for compatibility with LangGraph add_messages reducer
    normalized_messages = []
    try:
        for msg in messages:
            role = msg.role
            content_str = _normalize_content(msg.content)
            
            # Create appropriate LangChain Message object based on role
            if role == "user":
                normalized_messages.append(HumanMessage(content=content_str))
            elif role == "assistant":
                normalized_messages.append(AIMessage(content=content_str))
            elif role == "system":
                normalized_messages.append(SystemMessage(content=content_str))
            else:
                # Fallback to HumanMessage for unknown roles
                normalized_messages.append(HumanMessage(content=content_str))
    except Exception:
        # Fallback to empty messages on any unexpected structure
        normalized_messages = []
    
    return HouseholdState(
        user_input=processed_current_content,
        session_id=chat_request.session_id,
        current_app_user_id=current_app_user_id,
        medical_id=medical_id,
        uuid=request_uuid,
        messages=normalized_messages,
        lat=chat_request.latitude,
        lon=chat_request.longitude,
        version=version,
        chat_type=chat_type,
    )


