from backend.agents.base import SubAgent, HouseholdState
from backend.agents.decorators import agent
import logging
import os
import re
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

@agent(name="medical_agent")
class MedicalAgent(SubAgent):
    """
    Medical Agent - Đã được migrate logic từ MedicalService.
    """
    
    def __init__(self):
        super().__init__(name="medical_agent")
        self.include_in_graph = True

    async def arun(self, state: HouseholdState) -> dict:
        """
        Luồng xử lý chính được chuyển từ service sang agent.
        """
        query = state.user_input
        logger.info(f"MedicalAgent is analyzing: {query}")
        
        # 1. Phát hiện ý định
        intent_data = await self.detect_medical_intent(query)
        
        # 2. Xử lý cấp cứu nếu cần
        emergency_resp = self.handle_emergency_response(intent_data)
        if emergency_resp:
            return {"result": emergency_resp}
            
        # 3. Giả lập gọi LLM cho phản hồi chính (Sẽ được thay thế bằng LangGraph sau)
        # TODO: Tích hợp LangChain thật ở đây
        main_response = f"Đây là tư vấn y tế cho câu hỏi: '{query}'. Bạn nên nghỉ ngơi và theo dõi thêm."
        
        # 4. Thêm định dạng và disclaimer
        formatted_resp = self._add_basic_html_formatting(main_response)
        disclaimer = self._get_medical_disclaimer(intent_data.get("category", "general"))
        
        return {"result": f"{formatted_resp}\n{disclaimer}"}

    async def detect_medical_intent(self, query: str) -> dict:
        """Logic phân loại ý định."""
        # Tạm thời trả về mock giống MedicalService cũ
        return {"category": "symptoms", "urgency": "low"}

    def handle_emergency_response(self, intent_data: dict) -> str:
        """Xử lý các tình huống khẩn cấp (115)."""
        if intent_data.get("urgency") == "high":
            return "⚠️ CẢNH BÁO: Đây có vẻ là trường hợp khẩn cấp. Hãy gọi 115 ngay lập tức!"
        return ""

    def _get_medical_disclaimer(self, category: str) -> str:
        """Tạo disclaimer."""
        return "<p><i>Lưu ý: Thông tin chỉ mang tính tham khảo.</i></p>"

    def _add_basic_html_formatting(self, text: str) -> str:
        """Định dạng HTML cơ bản."""
        return f"<p>{text}</p>"
