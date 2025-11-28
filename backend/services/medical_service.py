import logging
import os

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

class MedicalService:
    """
    Service xử lý các tác vụ liên quan đến y tế.
    """
    
    @classmethod
    async def detect_medical_intent(cls, query: str) -> dict:
        """
        Phân loại ý định y tế bằng LLM.
        Trả về dictionary chứa category và độ tin cậy (nếu có).
        """
        # Load prompt
        prompt_path = os.path.join(os.path.dirname(__file__), "..", "config", "prompts", "vi", "intent_detection.md")
        try:
            with open(prompt_path, "r", encoding="utf-8") as f:
                prompt_template = f.read()
        except Exception as e:
            logger.error(f"Failed to load intent prompt: {e}")
            return {"category": "general_health", "confidence": 0.0}

        # Format prompt
        prompt = prompt_template.replace("{{user_input}}", query)

        # TODO: Triển khai gọi LLM thực tế qua LLMConfigService
        # Hiện tại giả lập kết quả trả về từ LLM
        logger.info(f"Calling LLM for intent detection: {query}")
        
        # Giả lập: nếu câu hỏi có từ 'thuốc' thì là 'medication', còn lại là 'general_health'
        # Đây là bước đệm trước khi tích hợp LangChain hoàn chỉnh
        if "thuốc" in query.lower():
            category = "medication"
        elif "đau" in query.lower() or "triệu chứng" in query.lower():
            category = "symptoms"
        else:
            category = "general_health"

        logger.info(f"LLM Intent Result: {category}")
        return {"category": category, "confidence": 0.85}
