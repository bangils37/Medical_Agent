import logging

logger = logging.getLogger(__name__)

# Danh sách các từ khóa y tế để phát hiện ý định (phiên bản đầu tiên)
# Phân loại sơ bộ:
# - Bệnh lý & Triệu chứng: bệnh, triệu chứng, sốt, đau, ho...
# - Thuốc & Điều trị: thuốc, điều trị, chẩn đoán, kháng sinh, toa thuốc...
# - Đối tượng & Chuyên gia: bác sĩ, dược sĩ, y tá...
# - Sức khỏe & Lối sống: sức khỏe, dị ứng, dinh dưỡng, thể dục...
MEDICAL_KEYWORDS = [
    "bệnh", "triệu chứng", "thuốc", "điều trị", "chẩn đoán", "phòng ngừa",
    "bác sĩ", "dược sĩ", "y tá", "sức khỏe", "dị ứng", "tiêm", "vaccine",
    "kháng sinh", "vitamin", "thực phẩm chức năng", "sốt", "đau", "cảm cúm",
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
