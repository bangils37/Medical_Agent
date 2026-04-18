from dataclasses import dataclass, field
from typing import Annotated, List, Dict, Optional, Any

# Tạm thời chưa cài langgraph nên comment lại hoặc dùng mock
# from langgraph.graph import add_messages

@dataclass
class HouseholdState:
    """
    Trạng thái chính của toàn bộ hệ thống (phiên bản khởi đầu cho Month 5).
    """
    session_id: str = field(metadata={"description": "ID của phiên làm việc hiện tại."})
    user_input: str = field(metadata={"description": "Nội dung văn bản đầu vào của người dùng."})
    
    # messages: Annotated[List, add_messages] = field(default_factory=list)
    messages: List = field(default_factory=list)
    
    result: str = field(default="", metadata={"description": "Kết quả xử lý của hệ thống."})

    def __getitem__(self, key):
        return getattr(self, key)

    def __setitem__(self, key, value):
        setattr(self, key, value)
    
    def get(self, key, default=None):
        return getattr(self, key, default)
