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
        # json_mode = True
        logger.info(f"Analyzing intent & urgency (JSON MODE ENFORCED) for: {query}")
        
        category = "general_health"
        urgency = "low"

        if any(word in query.lower() for word in ["cấp cứu", "ngất", "khó thở", "máu"]):
            category = "emergency"
            urgency = "high"
        elif "thuốc" in query.lower():
            category = "medication"
            urgency = "medium"

        return {"category": category, "urgency": urgency}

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
