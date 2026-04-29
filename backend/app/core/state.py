from dataclasses import dataclass, field
from typing import Annotated, List, Dict, Optional, Any

from langgraph.graph import add_messages


@dataclass
class HouseholdState:
    # input
    # user_id: str = field( metadata={"description": "ID của người dùng đang tương tác với hệ thống."})
    session_id: str = field(metadata={"description": "ID của phiên làm việc hiện tại."})
    user_input: str | list[Dict] = field(metadata={"description": "Nội dung văn bản đầu vào của người dùng."})
    current_app_user_id: int = field(default=None,
                                     metadata={"description": "ID của người dùng hiện đang sử dụng ứng dụng."})
    uuid: str = field(default=None, metadata={"description": "UUID."})
    medical_id: int = field(default=None, metadata={"description": "ID của gia đình liên kết với người dùng."})
    
    messages: Annotated[List, add_messages] = field(default_factory=list, metadata={
        "description": "A list of messages exchanged during the session."})
    
    # location input
    lat: float = field(default=None, metadata={"description": "Vĩ độ vị trí của người dùng."})
    lon: float = field(default=None, metadata={"description": "Kinh độ vị trí của người dùng."})
    
    # output
    safe: bool = field(default=True, metadata={"description": "Cho biết yêu cầu của người dùng có được coi là an toàn hay không."})
    safe_detail: str = field(default="", metadata={"description": "Chi tiết về đánh giá mức độ an toàn của yêu cầu người dùng."})
    reason: str = field(default="", metadata={"description": "Lý do cho hành động hoặc phản hồi của hệ thống."})
    intent: str = field(default="", metadata={"description": "Ý định được phát hiện từ đầu vào của người dùng."})
    result: str = field(default="", metadata={"description": "Kết quả xử lý của hệ thống, chẳng hạn như một phản hồi được tạo ra."})

    # LangGraph internal state
    remaining_steps: int = field(default=40, metadata={"description": "Số bước còn lại có thể thực hiện trong graph."})

    event_datas: List[Dict] = field(
        default_factory=list,
        metadata={"description": "Danh sách các dữ liệu sự kiện bổ sung, mỗi sự kiện là một dictionary."})
    
    is_command: Optional[bool] = False  # Thêm trường mới để chỉ ra có phải lệnh điều khiển không
    command_data: Optional[Dict[str, Any]] = None  # Thêm trường mới chứa thông tin lệnh điều khiển
    
    # Version and chat type information
    version: str = field(default="v1", metadata={"description": "API version being used"})
    chat_type: str = field(default="text", metadata={"description": "Chat type (text or voice)"})

    def __getitem__(self, key):
        return getattr(self, key)

    def __setitem__(self, key, value):
        setattr(self, key, value)
    
    def get(self, key, default=None):
        return getattr(self, key, default)
