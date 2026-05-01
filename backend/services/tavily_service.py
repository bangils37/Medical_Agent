import datetime
import logging
from typing import Dict, Optional, List, Any
import httpx

from backend.config.constants import VIETNAMESE_NEWS_DOMAINS
from backend.services.llm_config_service import create_service_llm_client
from backend.utils.timezone_utils import get_hanoi_now

logger = logging.getLogger(__name__)

class TavilyService:
    """Service for interacting with Tavily Search API directly using httpx."""

    def __init__(self, api_key: str, base_url: str = "https://api.tavily.com"):
        self.api_key = api_key
        self.base_url = base_url
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        self.timeout = 15.0

    async def _make_request(self, endpoint: str, data: Dict[str, Any], timeout: Optional[float] = None) -> Dict[str, Any]:
        """Helper to make direct HTTP requests to Tavily."""
        if not self.api_key:
            raise ValueError("Tavily API key is missing")
            
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        try:
            async with httpx.AsyncClient(timeout=timeout or self.timeout) as client:
                response = await client.post(url, headers=self.headers, json=data)
                response.raise_for_status()
                return response.json()
        except Exception as e:
            logger.error(f"Tavily API error in {endpoint}: {e}")
            return {"results": [], "error": str(e)}

    async def extract(self, urls: List[str], include_images: bool = False, extract_depth: str = "basic"):
        """Trích xuất nội dung từ URL."""
        data = {"urls": urls, "include_images": include_images, "extract_depth": extract_depth}
        return await self._make_request("extract", data, timeout=30.0)

    async def search(self, query: str, search_depth: str = "basic", max_results: int = 3, 
                     include_domains: Optional[List[str]] = None, exclude_domains: Optional[List[str]] = None):
        """Tìm kiếm Tavily."""
        data = {"query": query, "search_depth": search_depth, "max_results": max_results}
        if include_domains: data["include_domains"] = include_domains
        if exclude_domains: data["exclude_domains"] = exclude_domains
        return await self._make_request("search", data)

    async def search_with_summary(self, query: str, search_depth: str = "basic", max_results: int = 3,
                                  include_domains: Optional[List[str]] = None, exclude_domains: Optional[List[str]] = None,
                                  include_raw_content: bool = True, include_answer: str = "basic", country="vietnam",
                                  time_range: Optional[str] = None):
        """Tìm kiếm Tavily với tùy chọn lấy nội dung và tóm tắt."""
        data = {
            "query": query, "search_depth": search_depth, "max_results": max_results,
            "include_raw_content": include_raw_content, "include_answer": include_answer,
            "country": country, "time_range": time_range
        }
        if include_domains: data["include_domains"] = include_domains
        if exclude_domains: data["exclude_domains"] = exclude_domains
        return await self._make_request("search", data)

    async def search_and_summarize(self, query: str, include_domains: Optional[List[str]] = None):
        """Tìm kiếm và tổng hợp với khả năng tóm tắt tích hợp."""
        if not self.api_key or not query:
            return "Thiếu thông tin API key hoặc câu truy vấn."

        try:
            logger.info(f"Starting Tavily search for: '{query}'")
            search_results = await self.search_with_summary(
                query, include_domains=include_domains, max_results=5, 
                include_raw_content=True, include_answer="advanced"
            )

            if not search_results or "results" not in search_results:
                return f"Xin lỗi, tôi không tìm thấy kết quả nào cho '{query}'"

            if "answer" in search_results and search_results["answer"]:
                summary = search_results["answer"]
                if "results" in search_results and search_results["results"]:
                    summary += "\n\nNguồn tham khảo:\n"
                    for i, result in enumerate(search_results["results"][:3], 1):
                        summary += f"{i}. {result.get('title', 'Không có tiêu đề')} - {result.get('url', '')}\n"
                return summary

            return "Không thể trích xuất nội dung chi tiết."
        except Exception as e:
            logger.error(f"Error in search_and_summarize: {e}")
            return f"Có lỗi xảy ra: {str(e)}"

    async def handle_news_search(self, last_user_text: str, entities: Dict) -> str:
        search_query = entities.get("search_query", last_user_text)
        date_specificity = entities.get("date_specificity")
        focus_vietnamese = entities.get("focus_vietnamese")

        time_range = {"today": "day", "this_week": "week", "this_month": "month", "this_year": "year"}.get(date_specificity)
        
        try:
            results = await self.search_with_summary(
                search_query, search_depth="advanced", max_results=5,
                include_domains=VIETNAMESE_NEWS_DOMAINS if focus_vietnamese == 'vietnam' else None,
                include_answer="advanced", country=focus_vietnamese, time_range=time_range
            )
            
            summary = results.get("answer", "Không tìm thấy tóm tắt tin tức.")
            current_date = get_hanoi_now().strftime("%d/%m/%Y")
            
            return f"\n--- THÔNG TIN TÌM KIẾM ---\nNgày truy vấn: {current_date}\n{summary}\n--- KẾT THÚC ---"
        except Exception as e:
            logger.error(f"News search error: {e}")
            return "Lỗi tìm kiếm tin tức."

    async def handle_general_search(self, last_user_text: str, entities: Dict) -> str:
        search_query = entities.get("search_query", last_user_text)
        try:
            results = await self.search_with_summary(search_query, search_depth="advanced", max_results=5, include_answer="advanced")
            summary = results.get("answer", "Không tìm thấy thông tin.")
            return f"\n--- THÔNG TIN TÌM KIẾM ---\n{summary}\n--- KẾT THÚC ---"
        except Exception as e:
            logger.error(f"General search error: {e}")
            return "Lỗi tìm kiếm."
