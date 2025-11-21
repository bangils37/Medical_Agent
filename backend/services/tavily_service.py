import logging
from typing import Dict, Optional, List, Any
import httpx

from backend.config.constants import TRUSTED_MEDICAL_SOURCES

from backend.utils.helpers import retry_with_backoff

from backend.utils.token_counter import count_tokens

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

    @retry_with_backoff(retries=3, backoff_in_seconds=2.0)
    async def _make_request(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Helper to make direct HTTP requests to Tavily."""
        if not self.api_key:
            logger.warning("Tavily API key is missing. Search will not work.")
            return {"results": [], "error": "API key missing"}
            
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(url, headers=self.headers, json=data)
                
                # Nâng cấp từ Vấp ngã 2: Raise exception để retry_with_backoff bắt được
                if response.status_code == 429:
                    logger.error("Tavily Rate Limit hit!")
                    response.raise_for_status() 
                
                response.raise_for_status()
                return response.json()
        except Exception as e:
            logger.error(f"Tavily API error in {endpoint}: {e}")
            # Raise lại để decorator xử lý retry
            raise

    def _optimize_search_query(self, query: str) -> str:
        """
        Tối ưu hóa câu truy vấn trước khi gửi đi.
        """
        optimized = query.strip().replace("?", "")
        # Tự động chèn thêm từ khóa để định hướng kết quả y khoa
        if "y tế" not in optimized.lower() and "sức khỏe" not in optimized.lower():
            optimized += " thông tin y tế sức khỏe"
        return optimized

    async def search(self, query: str, search_depth: str = "basic", max_results: int = 5, use_trusted: bool = True):
        """
        Thực hiện tìm kiếm. Có thể lọc theo domain uy tín.
        """
        if not query:
            return {"results": [], "query": query, "message": "Query is empty"}

        # Tối ưu query trước khi search
        optimized_query = self._optimize_search_query(query)

        data = {
            "query": optimized_query, 
            "search_depth": search_depth, 
            "max_results": max_results
        }
        
        if use_trusted:
            data["include_domains"] = TRUSTED_MEDICAL_SOURCES
            
        logger.info(f"Searching Tavily (trusted={use_trusted}) for query: {query}")
        try:
            response = await self._make_request("search", data)
            
            # Đảm bảo kết quả trả về luôn có list results
            if not response or "results" not in response:
                logger.warning(f"No results found for query: {query}")
                return {"results": [], "query": query}
        except Exception as e:
            logger.error(f"Tavily search failed after retries: {e}")
            return {"results": [], "error": "Search service temporarily unavailable", "query": query}
            
        # [Vấp ngã 1]: Thử nghiệm lọc spam thủ công bằng URL
        filtered_results = self.filter_spam_urls(response.get("results", []))
        
        # Giới hạn tối đa 5 kết quả để tiết kiệm context
        response["results"] = filtered_results[:5]
            
        return response

    def filter_spam_urls(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Lọc bỏ các kết quả từ các trang spam hoặc không liên quan.
        Cách làm này hơi thủ công, có thể làm mất kết quả tốt.
        """
        spam_keywords = ["shopee", "lazada", "tiki", "ads", "coupon", "sale"]
        clean_results = []
        for res in results:
            url = res.get("url", "").lower()
            # Nếu URL chứa keyword spam thì bỏ qua
            if any(spam in url for spam in spam_keywords):
                logger.info(f"Filtered out spam URL: {url}")
                continue
            clean_results.append(res)
        return clean_results

    def format_results_for_llm(self, search_response: Dict[str, Any], max_tokens_per_result: int = 500) -> str:
        """
        Chuyển đổi kết quả search thành chuỗi văn bản.
        Sử dụng token counter để truncate thông minh hơn.
        """
        results = search_response.get("results", [])
        if not results:
            return "Không tìm thấy kết quả tìm kiếm nào phù hợp."
            
        formatted_text = "Dưới đây là một số thông tin tìm kiếm được:\n\n"
        for i, res in enumerate(results, 1):
            title = res.get("title", "N/A")
            content = res.get("content", "")
            url = res.get("url", "")
            
            # Nâng cấp Vấp ngã 3: Truncate dựa trên token thực tế
            token_count = count_tokens(content)
            if token_count > max_tokens_per_result:
                # Cắt bớt thô sơ nhưng có tính toán token hơn
                # (Thực tế nên cắt từ list tokens nhưng đây là bản dev nhanh)
                ratio = max_tokens_per_result / token_count
                cutoff = int(len(content) * ratio)
                content = content[:cutoff] + "... [nội dung bị cắt bớt để tối ưu token]"
                
            formatted_text += f"[{i}] Tiêu đề: {title}\n"
            formatted_text += f"Nội dung: {content}\n"
            formatted_text += f"Nguồn: {url}\n\n"
            
        return formatted_text

    # TODO: Thêm hàm extract nội dung từ URL sau khi search xong
