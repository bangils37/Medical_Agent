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
        Kiểm tra ý định y tế.
        Nâng cấp: Thêm bước kiểm tra ngữ cảnh (Context Check) để tránh bắt nhầm.
        """
        query_clean = query.lower().strip()
        if not query_clean:
            return False
            
        # Bước 1: Kiểm tra từ khóa (Keyword Matching)
        keyword_found = None
        for keyword in MEDICAL_KEYWORDS:
            if keyword in query_clean:
                keyword_found = keyword
                break
        
        if not keyword_found:
            return False
            
        # Bước 2: Kiểm tra ngữ cảnh (Context Check) - Tránh các câu cảm thán hoặc phi y tế
        # TODO: Sau này sẽ dùng LLM để phân loại chính xác hơn.
        # Hiện tại loại bỏ các câu quá ngắn hoặc mang tính cảm thán.
        if len(query_clean.split()) < 3:
            logger.info(f"Context check failed: query too short despite keyword '{keyword_found}'")
            return False
            
        logger.info(f"Medical intent detected! Keyword: {keyword_found}")
        return True
