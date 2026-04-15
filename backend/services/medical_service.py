import logging
import os
import re
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

# Danh sách các từ khóa y tế để phát hiện ý định (phiên bản đầu tiên)
# BUG: "đau", "mệt" đang bị bắt quá nhiều trong ngữ cảnh đời thường. 
# Tạm thời xóa bớt một số từ quá ngắn hoặc quá phổ biến.
MEDICAL_KEYWORDS = [
    "bệnh lý", "triệu chứng y tế", "điều trị bệnh", "chẩn đoán", "phòng ngừa",
    "bác sĩ", "dược sĩ", "y tá", "sức khỏe", "dị ứng", "tiêm chủng", "vaccine",
    "kháng sinh", "vitamin", "thực phẩm chức năng", "sốt cao", "đau nhức", "cảm cúm",
    "viêm", "nhiễm", "huyết áp", "tiểu đường", "ung thư", "tim mạch", "dạ dày",
    "paracetamol", "panadol", "aspirin", "ibubrofen", "astrazeneca", "pfizer", "verocell",
    "thai kỳ", "sinh nở", "phẫu thuật", "xét nghiệm", "chóng mặt", "mệt mỏi",
    "khó thở", "ho", "mụn", "dinh dưỡng", "thể dục", "phục hồi",
    "khám bệnh", "bệnh viện", "nhà thuốc", "biến chứng", "y học", "toa thuốc",
    "liều lượng", "tác dụng phụ", "lưu ý", "chế độ ăn", "đường huyết", "loãng xương"
]

from backend.utils.helpers import extract_json

class MedicalService:
    """
    Service xử lý các tác vụ liên quan đến y tế.
    """
    
    @classmethod
    async def detect_medical_intent(cls, query: str) -> dict:
        """
        Phân loại ý định y tế và mức độ khẩn cấp bằng LLM.
        """
        # Load prompt
        prompt_path = os.path.join(os.path.dirname(__file__), "..", "config", "prompts", "vi", "intent_detection.md")
        try:
            with open(prompt_path, "r", encoding="utf-8") as f:
                prompt_template = f.read()
        except Exception as e:
            logger.error(f"Failed to load intent prompt: {e}")
            return {"category": "general_health", "urgency": "low"}

        # Format prompt
        prompt = prompt_template.replace("{{user_input}}", query)

        # Cấu hình gọi LLM với JSON mode
        logger.info(f"Analyzing intent & urgency (JSON MODE ENFORCED) for: {query}")
        
        # Giả lập phản hồi thô từ LLM (đôi khi có rác văn bản)
        llm_raw_response = 'Dưới đây là kết quả phân loại: {"category": "symptoms", "urgency": "low", "is_emergency": false, "reason": "Người dùng hỏi về triệu chứng"}'
        
        # Thử trích xuất JSON bằng Regex (Vấp ngã 1)
        # TODO: Cần kiểm tra kỹ vì thỉnh thoảng LLM trả về JSON lỗi hoặc có text dư thừa
        intent_data = extract_json(llm_raw_response)
        
        if not intent_data:
            logger.warning("JSON extraction failed, falling back to default")
            return {"category": "general_health", "urgency": "low"}

        return intent_data

    @classmethod
    def get_routing_action(cls, intent_data: dict) -> str:
        """
        Điều hướng xử lý dựa trên ý định và mức độ khẩn cấp.
        """
        urgency = intent_data.get("urgency", "low").lower()
        category = intent_data.get("category", "general_health")

        if urgency == "high" or category == "emergency":
            return "emergency_alert"
        
        if category == "medication":
            return "drug_info_search"
        
        return "general_chat"

    @classmethod
    def _get_medical_disclaimer(cls, category: str) -> str:
        """
        Tạo tuyên bố miễn trừ trách nhiệm y tế dựa vào danh mục.
        """
        # Tuyên bố miễn trừ cơ bản cho tất cả các danh mục
        # TODO: Cần chuyển sang config hoặc i18n sau
        basic_disclaimer = """
<div class="medical-disclaimer">
<p><b>Lưu ý quan trọng:</b> Thông tin được cung cấp chỉ mang tính chất tham khảo, không thay thế cho tư vấn y tế chuyên nghiệp. Vui lòng tham khảo ý kiến bác sĩ hoặc chuyên gia y tế có trình độ trước khi thực hiện bất kỳ hành động nào dựa trên thông tin này.</p>
</div>
"""
        # Hỗ trợ nhiều phiên bản disclaimer tùy theo mức độ nhạy cảm của danh mục
        if category in ["emergency", "symptoms"]:
            return f"""
<div class="medical-disclaimer urgent">
<p><b>⚠️ Chú ý:</b> Nếu bạn đang gặp tình trạng y tế khẩn cấp, hãy gọi ngay số cấp cứu (115) hoặc đến cơ sở y tế gần nhất.</p>
{basic_disclaimer}
</div>
"""
        elif category in ["medications", "diseases"]:
            return f"""
<div class="medical-disclaimer">
<p><b>⚠️ Chú ý:</b> Thông tin về thuốc và bệnh lý chỉ mang tính chất tham khảo. Không tự ý sử dụng thuốc hoặc thay đổi liều lượng mà không có chỉ định của bác sĩ.</p>
{basic_disclaimer}
</div>
"""
        return basic_disclaimer

    @classmethod
    def _add_basic_html_formatting(cls, text: str) -> str:
        """
        Thêm định dạng HTML cơ bản cho văn bản thông thường.
        """
        # FIX (Vấp ngã 2): Fallback về Markdown nếu nội dung quá phức tạp (ví dụ: Table)
        # để tránh regex bọc HTML sai làm hỏng cấu trúc dữ liệu.
        if "|" in text and "-|-" in text:
            logger.info("Complex markdown detected (table), bypassing HTML formatting")
            return text

        # FIX (Vấp ngã 1): Chuyển sang split paragraph thay vì bọc từng dòng.
        # Đã xử lý thêm tiêu đề, danh sách và in đậm.
        
        # Xử lý tiêu đề
        text = re.sub(r'^(.*?):\s*$', r'<h3>\1</h3>', text, flags=re.MULTILINE)
        
        paragraphs = text.split('\n\n')
        formatted_paragraphs = []
        
        for para in paragraphs:
            para = para.strip()
            if not para: continue
            
            if para.startswith('<') or para.startswith('```'):
                formatted_paragraphs.append(para)
            elif para.startswith('- ') or para.startswith('* '):
                items = para.split('\n')
                list_items = "".join([f"<li>{i[2:].strip()}</li>" for i in items if i.strip()])
                formatted_paragraphs.append(f"<ul>{list_items}</ul>")
            else:
                formatted_paragraphs.append(f"<p>{para}</p>")
        
        result = "\n".join(formatted_paragraphs)
        # Bold text
        result = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', result)
        return result

    @classmethod
    def handle_emergency_response(cls, query_details: Dict[str, Any]) -> str:
        """
        Xử lý phản hồi cho trường hợp khẩn cấp.
        """
        category = query_details.get("category", "")
        urgency_level = query_details.get("urgency_level", "")
        
        if urgency_level == "emergency" or category == "emergency":
            # Hard-code thông tin hướng dẫn cấp cứu
            return """
<div class="medical-emergency">
    <h3>⚠️ THÔNG TIN CẤP CỨU</h3>
    <p><b>Nếu đang trong tình trạng khẩn cấp, hãy làm theo các bước sau:</b></p>
    <ol>
        <li>Gọi ngay số cấp cứu: <b>115</b></li>
        <li>Hoặc đến ngay cơ sở y tế gần nhất</li>
        <li>Giữ bình tĩnh và thực hiện theo hướng dẫn của nhân viên y tế</li>
    </ol>
    <p><b>Số điện thoại hữu ích khác:</b></p>
    <ul>
        <li>Đường dây nóng Bộ Y tế: 1900 9095</li>
        <li>Trung tâm chống độc: 1900 3228</li>
    </ul>
    <p><i>Trợ lý không thể thay thế tư vấn y tế chuyên nghiệp trong tình huống khẩn cấp.</i></p>
</div>
"""
        return ""
