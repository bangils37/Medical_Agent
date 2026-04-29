from datetime import datetime
from typing import Optional, List, Dict, Any, Union, Literal

from pydantic import BaseModel, Field, validator


class Event(BaseModel):
    """Biểu diễn một sự kiện."""
    event_id: str
    title: str
    date_description: str
    date: datetime  # Lưu trữ ngày được tính toán
    time: str
    description: Optional[str] = None
    participants: Optional[List[str]] = None
    created_by: Optional[str] = None

class Preferences(BaseModel):
    """Sở thích của thành viên."""
    food: str = Field(None, description="Món ăn yêu thích.")
    hobby: str = Field(None, description="Sở thích chính.")
    color: str = Field(None, description="Màu sắc yêu thích.")
    # Cho phép thêm các sở thích khác
    extra: Dict[str, Any] = Field(None, description="Các sở thích khác.")

class MessageContent(BaseModel):
    type: str
    text: Optional[str] = None
    html: Optional[str] = None
    image_url: Optional[Dict[str, str]] = None # Expects {"url": "data:..."}
    audio_data: Optional[str] = None # Base64 encoded

class Message(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: Union[str, MessageContent, List[MessageContent], None] = None  # Allow str, single object, or list for multimodal
    tool_calls: Optional[List[Dict[str, Any]]] = None  # For assistant messages with tool calls
    tool_call_id: Optional[str] = None  # For tool role messages

class ChatRequest(BaseModel):
    session_id: str
    app_user_id: Optional[str|int] = None
    medical_id: Optional[str|int] = None
    messages: List[Message]  # Required - unified messages list (history + current)
    content_type: str = "text"  # "text", "image", "audio"
    openai_api_key: Optional[str] = None
    tavily_api_key: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    stream: bool = False
    trace_id: Optional[str] = None
    
    @validator('messages')
    def validate_messages(cls, v):
        if not v or len(v) == 0:
            raise ValueError("messages list cannot be empty")
        if v[-1].role != "user":
            raise ValueError("last message must have role='user'")
        return v

class ChatResponse(BaseModel):
    session_id: str
    response_text: str
    response_metadata: Dict[str, Any]  # Contains: usage, trace_id, event_data, is_command, command_data
    audio_response: Optional[str] = None
    response_format: Optional[str] = "html"
    content_type: Optional[str] = "text"  # Reflect back the input type
    trace_id: Optional[str] = None  # ID theo dõi cho khả năng liên kết client-server

class MemberModel(BaseModel):
    name: str
    age: Optional[str] = None
    preferences: Optional[Dict[str, str]] = None

class EventModel(BaseModel):
    title: str
    date: str # Expects YYYY-MM-DD
    time: Optional[str] = "19:00"
    description: Optional[str] = None
    participants: Optional[List[str]] = None

class NoteModel(BaseModel):
    title: str
    content: str
    tags: Optional[List[str]] = None

class SearchRequest(BaseModel):
    query: str
    tavily_api_key: str
    openai_api_key: str
    is_news_query: Optional[bool] = None

class SuggestedQuestionsResponse(BaseModel):
    session_id: str
    app_user_id: Optional[str] = None
    suggested_questions: List[str]
    timestamp: str

# Thêm vào file models.py hiện có

class RecommendationSuggestion(BaseModel):
    id: str
    title: str
    description: str
    action: str
    icon: str
    priority: str  # high, medium, low
    details: Optional[str] = None

class CategoryRecommendationsResponse(BaseModel):
    category: str
    title: str
    content: Any  # Có thể là List, Dict hoặc các loại dữ liệu khác
    timestamp: Optional[str] = None
    error: Optional[str] = None
