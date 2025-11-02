import logging
from typing import Dict, Optional, List, Any
import httpx

logger = logging.getLogger(__name__)

class TavilyService:
    """
    Service for interacting with Tavily Search API.
    Initially using direct httpx calls to keep it lightweight.
    """

    def __init__(self, api_key: str, base_url: str = "https://api.tavily.com"):
        self.api_key = api_key
        self.base_url = base_url
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        self.timeout = 10.0 # Tạm để 10s, có vẻ Tavily đôi khi hơi chậm

    async def _make_request(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Helper to make direct HTTP requests to Tavily."""
        if not self.api_key:
            logger.warning("Tavily API key is missing. Search will not work.")
            return {"results": [], "error": "API key missing"}
            
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(url, headers=self.headers, json=data)
                response.raise_for_status()
                return response.json()
        except Exception as e:
            logger.error(f"Tavily API error in {endpoint}: {e}")
            # TODO: Cần handle retry hoặc fallback ở đây
            return {"results": [], "error": str(e)}

    async def search(self, query: str, search_depth: str = "basic", max_results: int = 5):
        """
        Thực hiện tìm kiếm cơ bản.
        """
        if not query:
            return {"results": [], "query": query, "message": "Query is empty"}

        data = {
            "query": query, 
            "search_depth": search_depth, 
            "max_results": max_results
        }
        logger.info(f"Searching Tavily for query: {query}")
        response = await self._make_request("search", data)
        
        # Đảm bảo kết quả trả về luôn có list results
        if not response or "results" not in response:
            logger.warning(f"No results found for query: {query}")
            return {"results": [], "query": query}
            
        return response

    # TODO: Thêm hàm extract nội dung từ URL sau khi search xong
    # TODO: Thêm logic parse kết quả để LLM dễ đọc hơn
