from typing import Dict, Any, Optional
from backend.utils.logging import get_logger

logger = get_logger(__name__)

class BaseApiService:
    """
    Lớp cơ sở cho các dịch vụ gọi API bên ngoài.
    Hỗ trợ cấu hình cơ bản và xử lý phản hồi.
    """
    
    def __init__(self, name: str, base_url: str):
        self.name = name
        self.base_url = base_url
        self.headers = {"Content-Type": "application/json"}
        
    def get_headers(self):
        return self.headers

    def handle_response(self, response):
        """
        Xử lý phản hồi từ API.
        """
        if response.status_code == 200:
            return response.json()
        else:
            logger.error(f"API {self.name} error: {response.status_code}")
            return None

    async def _request(self, method: str, path: str, **kwargs):
        """
        Phương thức gọi API async (placeholder).
        Sẽ tích hợp httpx ở commit sau.
        """
        logger.info(f"Making {method} request to {self.base_url}{path}")
        # TODO: Implement async request logic with httpx
        return None
