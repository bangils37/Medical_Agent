import logging
import os
from typing import Dict, Any, Optional
from backend.agents.medical_agent.agent import MedicalAgent
from backend.app.core.state import HouseholdState

logger = logging.getLogger(__name__)

class MedicalService:
    """
    Service xử lý các tác vụ liên quan đến y tế.
    Đã được chuyển sang sử dụng MedicalAgent để chuẩn bị cho kiến trúc Graph.
    """
    
    # Singleton agent instance
    _agent = MedicalAgent()

    @classmethod
    async def detect_medical_intent(cls, query: str) -> dict:
        """
        Backward compatibility: Sử dụng agent mới để phân loại.
        """
        # Chúng ta giả lập gọi agent.arun hoặc gọi method cụ thể
        # Để giữ signature cũ, chúng ta gọi method của agent
        return await cls._agent.detect_medical_intent(query)

    @classmethod
    def get_routing_action(cls, intent_data: dict) -> str:
        """Logic điều hướng cũ."""
        urgency = intent_data.get("urgency", "low").lower()
        if urgency == "high":
            return "emergency_alert"
        return "general_chat"

    @classmethod
    def _get_medical_disclaimer(cls, category: str) -> str:
        """Delegate to agent."""
        return cls._agent._get_medical_disclaimer(category)

    @classmethod
    def _add_basic_html_formatting(cls, text: str) -> str:
        """Delegate to agent."""
        return cls._agent._add_basic_html_formatting(text)

    @classmethod
    def handle_emergency_response(cls, intent_data: dict) -> str:
        """Delegate to agent."""
        return cls._agent.handle_emergency_response(intent_data)
