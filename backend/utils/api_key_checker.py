"""
Utility để kiểm tra và xử lý API keys
"""
import os
from typing import Dict, Optional
from backend.config.constants import (
    TAVILY_API_KEY_ENV
)
from backend.utils.logging import get_logger

logger = get_logger(__name__)

class APIKeyChecker:
    """Kiểm tra và quản lý API keys"""

    @staticmethod
    def get_search_api_key() -> Optional[str]:
        """Lấy API key cho search service"""
        if TAVILY_API_KEY_ENV:
            return TAVILY_API_KEY_ENV
        else:
            logger.warning("Thiếu TAVILY_API_KEY")
            return None
    
    @staticmethod
    def create_fallback_response(service_name: str) -> str:
        """Tạo phản hồi fallback khi thiếu API key"""
        fallback_messages = {
            "search": "Xin lỗi, dịch vụ tìm kiếm hiện không khả dụng. Vui lòng thử lại sau.",
            "medical": "Xin lỗi, dịch vụ thông tin y tế hiện không khả dụng. Vui lòng tham khảo ý kiến bác sĩ hoặc các nguồn y tế chính thống.",
        }
        
        return fallback_messages.get(service_name, "Xin lỗi, dịch vụ hiện không khả dụng. Vui lòng thử lại sau.")
