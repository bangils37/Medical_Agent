import logging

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
    async def detect_medical_intent(cls, query: str) -> bool:
        """
        Kiểm tra nhanh xem câu hỏi có liên quan đến y tế không.
        Tối ưu hóa: Loại bỏ khoảng trắng thừa và kiểm tra từ khóa chính xác hơn.
        """
        query_clean = query.lower().strip()
        if not query_clean:
            return False
            
        # Kiểm tra sự tồn tại của từ khóa trong query
        for keyword in MEDICAL_KEYWORDS:
            if keyword in query_clean:
                logger.info(f"Medical intent detected by keyword: {keyword}")
                return True
        return False
