import json
import logging
import re
from typing import Dict, Optional, List, Any, Tuple

from backend.config.constants import TRUSTED_MEDICAL_SOURCES, TAVILY_API_KEY_ENV
from backend.services.llm_config_service import create_service_llm_client
from backend.services.tavily_service import TavilyService

logger = logging.getLogger(__name__)

# Danh sách các domain y tế uy tín Việt Nam


# Danh sách các từ khóa y tế để phát hiện ý định
MEDICAL_KEYWORDS = [
    "bệnh", "triệu chứng", "thuốc", "điều trị", "chẩn đoán", "phòng ngừa",
    "bác sĩ", "dược sĩ", "y tá", "sức khỏe", "dị ứng", "tiêm", "vaccine",
    "kháng sinh", "vitamin", "thực phẩm chức năng", "sốt", "đau", "cảm cúm",
    "viêm", "nhiễm", "huyết áp", "tiểu đường", "ung thư", "tim mạch", "dạ dày",
    "thai kỳ", "sinh nở", "phẫu thuật", "xét nghiệm", "chóng mặt", "mệt mỏi",
    "khó thở", "ho", "mụn", "dị ứng", "dinh dưỡng", "thể dục", "phục hồi",
    "khám bệnh", "bệnh viện", "nhà thuốc", "biến chứng", "y học", "toa thuốc",
    "liều lượng", "tác dụng phụ", "lưu ý", "chế độ ăn", "đường huyết", "loãng xương"
]

class MedicalService:
    """
    Agent chuyên về y tế, cung cấp thông tin sức khỏe từ các nguồn đáng tin cậy,
    xử lý câu hỏi về bệnh tật, thuốc men, dinh dưỡng và chăm sóc sức khỏe.
    """
    
    @classmethod
    async def detect_medical_intent(cls, query: str, openai_api_key: str, version: str = "v1") -> Tuple[bool, Optional[Dict[str, Any]]]:
        """
        Phát hiện xem câu hỏi có liên quan đến y tế không và phân loại chi tiết.
        
        Args:
            query: Câu hỏi của người dùng
            openai_api_key: API key của OpenAI
            
        Returns:
            Tuple (is_medical_query, query_details)
        """
        # Kiểm tra nhanh bằng từ khóa
        query_lower = query.lower()
        keyword_match = any(keyword in query_lower for keyword in MEDICAL_KEYWORDS)
        
        # Nếu không có từ khóa y tế, khả năng thấp
        if not keyword_match:
            return False, None
            
        try:
            # client = get_openai_client(api_key=openai_api_key)
            # model = AZURE_OPENAI_DEPLOYMENT if AZURE_OPENAI_API_KEY else "gpt-4o-mini"
            
            system_prompt = """
Bạn là hệ thống phân loại câu hỏi y tế của Medical-Workflow-Service thông minh. Nhiệm vụ của bạn là:

1. Xác định xem câu hỏi có liên quan đến y tế, sức khỏe, thuốc men, dinh dưỡng hay không (`is_medical_query`)
2. Nếu là câu hỏi y tế, xác định danh mục chủ đề cụ thể (`category`)
3. Đánh giá mức độ cấp bách của câu hỏi (`urgency_level`)
4. Nêu rõ liệu câu hỏi có yêu cầu chẩn đoán cụ thể không (`requires_diagnosis`)
5. Xác định có liên quan đến trẻ em, người lớn tuổi, phụ nữ mang thai hoặc đối tượng đặc biệt nào không (`special_population`)
6. Tạo một truy vấn tìm kiếm tối ưu để tra cứu thông tin y tế (`search_query`)

Các danh mục y tế bao gồm:
- "general_health": sức khỏe tổng quát, phòng bệnh, lối sống
- "symptoms": các triệu chứng, dấu hiệu bệnh
- "medications": thuốc, tác dụng, liều lượng, tác dụng phụ
- "diseases": bệnh cụ thể, tình trạng y tế 
- "nutrition": dinh dưỡng, chế độ ăn uống, thực phẩm chức năng
- "emergency": tình huống khẩn cấp, cấp cứu
- "mental_health": sức khỏe tâm thần, tâm lý
- "first_aid": sơ cứu, xử lý tình huống
- "pregnancy": thai kỳ, sinh nở
- "child_health": sức khỏe trẻ em
- "elderly_care": chăm sóc người cao tuổi
- "chronic_conditions": bệnh mãn tính (tiểu đường, huyết áp...)

Cấp độ khẩn cấp:
- "low": câu hỏi thông tin chung, không yêu cầu phản hồi ngay
- "medium": có lo ngại sức khỏe nhẹ, cần thông tin sớm
- "high": triệu chứng đáng lo ngại, cần ý kiến y tế sớm
- "emergency": tình huống cấp cứu, cần hỗ trợ y tế ngay lập tức

Trả lời DƯỚI DẠNG JSON HỢP LỆ với các trường: is_medical_query (boolean), category (string), urgency_level (string), requires_diagnosis (boolean), special_population (string hoặc null), search_query (string).

Nếu không phải câu hỏi y tế, vẫn trả về JSON đầy đủ nhưng đặt is_medical_query = false và các trường khác là null.
"""

            # Use centralized configuration
            client = create_service_llm_client(
                service_name="medical_service",
                version=version,
                response_format={"type": "json_object"}
            )
            response = await client.ainvoke([
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Câu hỏi của người dùng: \"{query}\""}
                ])

            result_str = response.choices[0].message.content
            logger.info(f"detect_medical_intent (raw) result: {result_str}")

            try:
                result = json.loads(result_str)
                is_medical_query = result.get("is_medical_query", False)
                
                if is_medical_query:
                    query_details = {
                        "category": result.get("category"),
                        "urgency_level": result.get("urgency_level"),
                        "requires_diagnosis": result.get("requires_diagnosis", False),
                        "special_population": result.get("special_population"),
                        "search_query": result.get("search_query")
                    }
                    
                    logger.info(f"Detected medical query: {query_details}")
                    return True, query_details
                else:
                    return False, None
                    
            except (json.JSONDecodeError, TypeError) as e:
                logger.error(f"Failed to decode JSON from detect_medical_intent: {e}. Raw: {result_str}")
                # Nếu đã có kết quả keyword match, thì vẫn có thể là câu hỏi y tế dù AI trả về lỗi
                if keyword_match:
                    return True, {"category": "general_health", "search_query": query}
                return False, None
                
        except Exception as e:
            logger.error(f"Error calling OpenAI in detect_medical_intent: {e}", exc_info=True)
            if keyword_match:
                return True, {"category": "general_health", "search_query": query}
            return False, None
    
    @classmethod
    async def search_medical_information(cls, 
                                       search_query: str, 
                                       tavily_api_key: str,
                                       category: str = "general_health") -> Dict[str, Any]:
        """
        Tìm kiếm thông tin y tế từ các nguồn đáng tin cậy.
        
        Args:
            search_query: Câu truy vấn tìm kiếm
            tavily_api_key: API key của Tavily
            openai_api_key: API key của OpenAI
            category: Danh mục y tế
            
        Returns:
            Dict chứa kết quả tìm kiếm và phân tích
        """
        # Tối ưu hóa truy vấn tìm kiếm dựa vào danh mục
        optimized_query = cls._optimize_search_query(search_query, category)
        
        try:
            # Tìm kiếm thông tin từ các nguồn uy tín
            search_result = await TavilyService(TAVILY_API_KEY_ENV).search_and_summarize(
                optimized_query,
                include_domains=TRUSTED_MEDICAL_SOURCES
            )
            
            # Phân tích và làm phong phú thông tin y tế
            enriched_info = await cls._enrich_medical_information(
                search_result,
                search_query,
                category
            )
            
            return {
                "original_query": search_query,
                "optimized_query": optimized_query,
                "search_result": search_result,
                "enriched_info": enriched_info,
                "sources": cls._extract_sources_from_search_result(search_result),
                "disclaimer": cls._get_medical_disclaimer(category)
            }
            
        except Exception as e:
            logger.error(f"Error searching medical information: {e}", exc_info=True)
            return {
                "error": f"Không thể tìm kiếm thông tin y tế: {str(e)}",
                "disclaimer": cls._get_medical_disclaimer(category)
            }
    
    @classmethod
    def _optimize_search_query(cls, query: str, category: str) -> str:
        """
        Tối ưu hóa truy vấn tìm kiếm dựa vào danh mục y tế.
        """
        category_keywords = {
            "general_health": ["sức khỏe", "phòng bệnh", "lối sống khỏe mạnh"],
            "symptoms": ["triệu chứng", "dấu hiệu", "nhận biết"],
            "medications": ["thuốc", "dược phẩm", "tác dụng phụ", "liều lượng"],
            "diseases": ["bệnh", "tình trạng", "điều trị", "phòng ngừa"],
            "nutrition": ["dinh dưỡng", "chế độ ăn", "thực phẩm"],
            "emergency": ["cấp cứu", "khẩn cấp", "sơ cứu"],
            "mental_health": ["tâm lý", "tâm thần", "stress", "lo âu"],
            "first_aid": ["sơ cứu", "cấp cứu", "xử lý"],
            "pregnancy": ["thai kỳ", "mang thai", "sinh nở"],
            "child_health": ["trẻ em", "trẻ sơ sinh", "trẻ nhỏ"],
            "elderly_care": ["người cao tuổi", "người già", "lão khoa"],
            "chronic_conditions": ["bệnh mãn tính", "kiểm soát", "quản lý"]
        }
        
        # Thêm từ khóa danh mục vào truy vấn nếu chưa có
        keywords = category_keywords.get(category, [])
        
        for keyword in keywords:
            if keyword not in query.lower():
                query = f"{query} {keyword}"
                break
        
        # Thêm từ khóa nguồn uy tín
        if "bộ y tế" not in query.lower() and "cơ quan y tế" not in query.lower():
            query = f"{query} nguồn y tế uy tín"
            
        return query
    
    @classmethod
    async def _enrich_medical_information(cls, 
                                        search_result: str, 
                                        original_query: str,
                                        category: str,
                                        version: str = "v1") -> str:
        """
        Phân tích và làm phong phú thông tin y tế từ kết quả tìm kiếm.
        """
        try:
            system_prompt = f"""
Bạn là cố vấn y tế chuyên môn, nhiệm vụ của bạn là phân tích và tổng hợp thông tin y tế từ các nguồn uy tín để đưa ra câu trả lời chính xác, dễ hiểu, nhưng vẫn mang tính chuyên môn.

Dựa trên thông tin tìm kiếm được, hãy:
1. Đánh giá độ tin cậy của thông tin
2. Tổng hợp các ý kiến thống nhất từ nhiều nguồn
3. Chỉ ra điểm khác biệt giữa các nguồn (nếu có)
4. Sắp xếp thông tin từ quan trọng nhất đến ít quan trọng hơn
5. Đơn giản hóa ngôn ngữ y khoa phức tạp nhưng vẫn giữ tính chính xác
6. Tránh đưa ra chẩn đoán riêng, chỉ trích dẫn từ nguồn uy tín
7. Đưa ra lưu ý quan trọng về thông tin sai lệch phổ biến (nếu có)

Danh mục câu hỏi hiện tại: {category}

LƯU Ý QUAN TRỌNG: 
- KHÔNG bao giờ đưa ra chẩn đoán cá nhân, luôn nhắc người dùng tham khảo ý kiến bác sĩ
- Đặc biệt thận trọng với thông tin liên quan đến trẻ em, phụ nữ mang thai hoặc bệnh nặng
- Chỉ trích dẫn từ các nguồn uy tín, không đưa thông tin không có cơ sở
- Đảm bảo định dạng HTML rõ ràng, dễ đọc (sử dụng thẻ p, h3, h4, ul, li, b, i)
"""

            # Use centralized configuration
            client = create_service_llm_client(
                service_name="medical_service",
                version=version
            )
            response = await client.ainvoke([
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"""
Câu hỏi của người dùng: "{original_query}"

Thông tin tìm được từ các nguồn uy tín:

{search_result}

Hãy phân tích và tổng hợp thành câu trả lời chi tiết, chính xác và dễ hiểu.
"""}
                ])

            enriched_info = response.choices[0].message.content
            
            # Kiểm tra xem enriched_info có HTML hợp lệ không
            if not cls._has_basic_html(enriched_info):
                enriched_info = cls._add_basic_html_formatting(enriched_info)
                
            return enriched_info
            
        except Exception as e:
            logger.error(f"Error enriching medical information: {e}", exc_info=True)
            return f"<p>Đã có lỗi khi phân tích thông tin y tế. Dưới đây là thông tin gốc từ tìm kiếm:</p><div>{search_result}</div>"
    
    @classmethod
    def _extract_sources_from_search_result(cls, search_result: str) -> List[str]:
        """
        Trích xuất danh sách nguồn từ kết quả tìm kiếm.
        """
        sources = []
        
        # Tìm các URL trong kết quả tìm kiếm
        url_pattern = r'https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+'
        urls = re.findall(url_pattern, search_result)
        
        for url in urls:
            # Lọc các domain uy tín và thêm vào danh sách nguồn
            for domain in TRUSTED_MEDICAL_SOURCES:
                if domain in url and url not in sources:
                    sources.append(url)
                    break
        
        return sources[:5]  # Giới hạn số lượng nguồn
    
    @classmethod
    def _get_medical_disclaimer(cls, category: str) -> str:
        """
        Tạo tuyên bố miễn trừ trách nhiệm y tế dựa vào danh mục.
        """
        # Tuyên bố miễn trừ cơ bản cho tất cả các danh mục
        basic_disclaimer = """
<div class="medical-disclaimer">
<p><b>Lưu ý quan trọng:</b> Thông tin được cung cấp chỉ mang tính chất tham khảo, không thay thế cho tư vấn y tế chuyên nghiệp. Vui lòng tham khảo ý kiến bác sĩ hoặc chuyên gia y tế có trình độ trước khi thực hiện bất kỳ hành động nào dựa trên thông tin này.</p>
</div>
"""
        
        # Tuyên bố miễn trừ bổ sung dựa vào danh mục
        if category in ["emergency", "symptoms"]:
            return f"""
<div class="medical-disclaimer urgent">
<p><b>⚠️ Chú ý:</b> Nếu bạn đang gặp tình trạng y tế khẩn cấp, hãy gọi ngay số cấp cứu (115) hoặc đến cơ sở y tế gần nhất. Không tự chẩn đoán hoặc tự điều trị dựa trên thông tin này.</p>
{basic_disclaimer}
</div>
"""
        elif category in ["medications", "diseases"]:
            return f"""
<div class="medical-disclaimer">
<p><b>⚠️ Chú ý:</b> Thông tin về thuốc và bệnh lý chỉ mang tính chất tham khảo. Không tự ý sử dụng thuốc hoặc thay đổi liều lượng mà không có chỉ định của bác sĩ. Mỗi trường hợp bệnh lý đều có đặc điểm riêng cần được đánh giá bởi chuyên gia y tế.</p>
{basic_disclaimer}
</div>
"""
        elif category in ["child_health", "pregnancy"]:
            return f"""
<div class="medical-disclaimer">
<p><b>⚠️ Chú ý:</b> Thông tin về sức khỏe trẻ em và thai kỳ đặc biệt nhạy cảm. Luôn tham khảo ý kiến bác sĩ nhi khoa hoặc sản khoa để được tư vấn phù hợp với trường hợp cụ thể của bạn.</p>
{basic_disclaimer}
</div>
"""
        else:
            return basic_disclaimer
    
    @classmethod
    def _has_basic_html(cls, text: str) -> bool:
        """
        Kiểm tra xem văn bản đã có định dạng HTML cơ bản chưa.
        """
        html_patterns = [r'<h[1-6]>', r'<p>', r'<ul>', r'<li>', r'<b>', r'<i>']
        return any(re.search(pattern, text) for pattern in html_patterns)
    
    @classmethod
    def _add_basic_html_formatting(cls, text: str) -> str:
        """
        Thêm định dạng HTML cơ bản cho văn bản thông thường.
        """
        # Xử lý tiêu đề
        text = re.sub(r'^(.*?):\s*$', r'<h3>\1</h3>', text, flags=re.MULTILINE)
        
        # Xử lý đoạn văn
        paragraphs = text.split('\n\n')
        formatted_paragraphs = []
        
        for para in paragraphs:
            if para.strip():
                if not para.strip().startswith('<'):
                    formatted_para = f"<p>{para.strip()}</p>"
                    formatted_paragraphs.append(formatted_para)
                else:
                    formatted_paragraphs.append(para.strip())
        
        formatted_text = '\n'.join(formatted_paragraphs)
        
        # Xử lý in đậm cho các thuật ngữ y tế quan trọng
        medical_terms = ["chẩn đoán", "triệu chứng", "điều trị", "lưu ý", "khuyến cáo", 
                         "Lưu ý", "Chú ý", "Cảnh báo", "Quan trọng", "không nên"]
        
        for term in medical_terms:
            formatted_text = re.sub(f'\\b{term}\\b', f'<b>{term}</b>', formatted_text)
        
        return formatted_text
    
    @classmethod
    def format_medical_response(cls, medical_info: Dict[str, Any]) -> str:
        """
        Định dạng thông tin y tế thành phản hồi HTML cho người dùng.
        
        Args:
            medical_info: Thông tin y tế đã tìm kiếm và phân tích
            
        Returns:
            Chuỗi HTML chứa phản hồi y tế định dạng
        """
        if "error" in medical_info:
            return f"""
<div class="medical-response">
    <h3>Không thể tìm thông tin y tế</h3>
    <p>{medical_info['error']}</p>
    <p>Vui lòng thử lại với câu hỏi cụ thể hơn hoặc liên hệ với chuyên gia y tế để được tư vấn.</p>
    {medical_info.get('disclaimer', '')}
</div>
"""
        
        # Trích xuất thông tin từ medical_info
        original_query = medical_info.get("original_query", "")
        enriched_info = medical_info.get("enriched_info", "")
        sources = medical_info.get("sources", [])
        disclaimer = medical_info.get("disclaimer", "")
        
        # Tạo phần nguồn tham khảo
        sources_html = ""
        if sources:
            sources_html = """
<div class="medical-sources">
    <h4>Nguồn tham khảo:</h4>
    <ul>
"""
            for i, source in enumerate(sources):
                sources_html += f"        <li><a href=\"{source}\" target=\"_blank\">Nguồn {i+1}</a></li>\n"
            
            sources_html += "    </ul>\n</div>"
        
        # Kết hợp các phần thành phản hồi cuối cùng
        response = f"""
<div class="medical-response">
    {enriched_info}
    
    {sources_html}
    
    {disclaimer}
</div>
"""
        
        return response
    
    @classmethod
    def handle_emergency_response(cls, query_details: Dict[str, Any]) -> str:
        """
        Xử lý phản hồi cho trường hợp khẩn cấp.
        
        Args:
            query_details: Chi tiết truy vấn y tế
            
        Returns:
            Chuỗi HTML chứa hướng dẫn khẩn cấp
        """
        category = query_details.get("category", "")
        urgency_level = query_details.get("urgency_level", "")
        
        if urgency_level == "emergency":
            return """
<div class="medical-emergency">
    <h3>⚠️ THÔNG TIN CẤP CỨU</h3>
    <p><b>Nếu đang trong tình trạng khẩn cấp, hãy làm theo các bước sau:</b></p>
    <ol>
        <li>Gọi ngay số cấp cứu: <b>115</b></li>
        <li>Hoặc đến ngay cơ sở y tế gần nhất</li>
        <li>Nếu có thể, hãy thực hiện sơ cứu cơ bản trong khi chờ hỗ trợ y tế</li>
    </ol>
    <p><b>Số điện thoại hữu ích:</b></p>
    <ul>
        <li>Cấp cứu: 115</li>
        <li>Đường dây nóng Bộ Y tế: 1900 9095</li>
        <li>Trung tâm chống độc: 19003228</li>
    </ul>
    <p>Trợ lý không thể thay thế tư vấn y tế chuyên nghiệp trong tình huống khẩn cấp. Vui lòng liên hệ với nhân viên y tế ngay lập tức.</p>
</div>
"""
        elif category == "emergency" or urgency_level == "high":
            return """
<div class="medical-urgent">
    <h3>⚠️ Lưu ý quan trọng</h3>
    <p>Câu hỏi của bạn có thể liên quan đến tình trạng y tế cần được chăm sóc kịp thời. Nếu bạn hoặc người khác đang gặp các triệu chứng nghiêm trọng, hãy cân nhắc:</p>
    <ul>
        <li>Liên hệ với bác sĩ hoặc chuyên gia y tế ngay lập tức</li>
        <li>Gọi cấp cứu (115) nếu tình trạng xấu đi</li>
        <li>Đến phòng cấp cứu hoặc cơ sở y tế gần nhất</li>
    </ul>
    <p>Tôi sẽ cung cấp thông tin tham khảo, nhưng thông tin này không thay thế cho việc thăm khám trực tiếp.</p>
</div>
"""
        return ""
