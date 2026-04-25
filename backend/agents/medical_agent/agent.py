from backend.agents.base import SubAgent, HouseholdState
from backend.agents.decorators import agent
import logging
from typing import List, Callable, Optional

logger = logging.getLogger(__name__)

@agent(name="medical_agent")
class MedicalAgent(SubAgent):
    """
    Medical Agent - Đã hỗ trợ Dependency Injection cho tools.
    """
    
    def __init__(self, tools: Optional[List[Callable]] = None):
        super().__init__(name="medical_agent", tools=tools)
        self.include_in_graph = True

    async def arun(self, state: HouseholdState) -> dict:
        """..."""
        # Logic xử lý ở đây sẽ sử dụng self.get_tools() trong tương lai
        return await super().arun(state) # placeholder

    # Rest of the methods...
    async def detect_medical_intent(self, query: str) -> dict:
        return {"category": "symptoms", "urgency": "low"}

    def handle_emergency_response(self, intent_data: dict) -> str:
        if intent_data.get("urgency") == "high":
            return "⚠️ CẢNH BÁO: Đây có vẻ là trường hợp khẩn cấp. Hãy gọi 115 ngay lập tức!"
        return ""

    def _get_medical_disclaimer(self, category: str) -> str:
        return "<p><i>Lưu ý: Thông tin chỉ mang tính tham khảo.</i></p>"

    def _add_basic_html_formatting(self, text: str) -> str:
        return f"<p>{text}</p>"
