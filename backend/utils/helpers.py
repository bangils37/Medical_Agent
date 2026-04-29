import logging

from typing import List
logger = logging.getLogger('helper')


import unicodedata

def normalize_vietnamese_text(text: str) -> str:
    """
    Chuẩn hóa văn bản tiếng Việt để so sánh dễ dàng hơn.
    - Chuyển thành chữ thường.
    - Loại bỏ dấu thanh điệu.
    - Xóa khoảng trắng thừa.
    - Xử lý một số từ đồng nghĩa cơ bản.
    """
    if not text:
        return ""
    
    # Chuyển thành chữ thường
    text = text.lower().strip()
    
    # Loại bỏ dấu thanh điệu (combining marks)
    text = unicodedata.normalize('NFD', text)
    text = ''.join(char for char in text if unicodedata.category(char) != 'Mn')
    
    # Xử lý một số từ đồng nghĩa hoặc biến thể phổ biến
    synonym_map = {
        "mong": "mung", # mồng -> mùng
    }
    for original, replacement in synonym_map.items():
        text = text.replace(original, replacement)
        
    # Xóa khoảng trắng thừa
    text = ' '.join(text.split())
    
    return text

def expand_vietnamese_keywords(keywords: List[str]) -> List[str]:
    """
    Expand keywords để cover Vietnamese variants
    """
    expanded = []
    
    vietnamese_variants = {
    # ============================================
    # 1. BIẾN THỂ VỀ NGÀY ÂM LỊCH
    # ============================================
    
    # --- Mùng/Mồng 1 ---
    "mùng 1": ["mùng 1", "mồng 1", "mùng một", "mồng một", "ngày đầu tháng âm"],
    "mồng 1": ["mùng 1", "mồng 1", "mùng một", "mồng một", "ngày đầu tháng âm"],
    # Các biến thể của "mùng"
    "mùng": ["mùng", "mồng"],
    "mồng": ["mùng", "mồng"],
    
    # --- Rằm (Ngày 15 Âm lịch) ---
    "rằm": ["rằm", "ngày rằm", "15 âm lịch", "ngày 15 âm lịch", "mười lăm âm lịch", "giữa tháng âm"],
    "15 âm lịch": ["rằm", "ngày rằm", "15 âm lịch", "ngày 15 âm lịch", "mười lăm âm lịch"],
    
    # --- Ngày Âm lịch Nói chung ---
    "âm lịch": ["âm lịch", "âm", "al", "lịch âm", "lịch ta"],
    
    # ============================================
    # 2. BIẾN THỂ VỀ THỨ TRONG TUẦN
    # ============================================
    
    # --- Thứ Hai ---
    "thứ hai": ["thứ hai", "thứ 2", "t2"],
    "thứ 2": ["thứ hai", "thứ 2", "t2"],
    "t2": ["thứ hai", "thứ 2", "t2"],
    
    # --- Thứ Ba ---
    "thứ ba": ["thứ ba", "thứ 3", "t3"],
    "thứ 3": ["thứ ba", "thứ 3", "t3"],
    "t3": ["thứ ba", "thứ 3", "t3"],

    # --- Thứ Tư ---
    "thứ tư": ["thứ tư", "thứ 4", "t4"],
    "thứ 4": ["thứ tư", "thứ 4", "t4"],
    "t4": ["thứ tư", "thứ 4", "t4"],
    
    # --- Thứ Năm ---
    "thứ năm": ["thứ năm", "thứ 5", "t5"],
    "thứ 5": ["thứ năm", "thứ 5", "t5"],
    "t5": ["thứ năm", "thứ 5", "t5"],

    # --- Thứ Sáu ---
    "thứ sáu": ["thứ sáu", "thứ 6", "t6"],
    "thứ 6": ["thứ sáu", "thứ 6", "t6"],
    "t6": ["thứ sáu", "thứ 6", "t6"],
    
    # --- Thứ Bảy ---
    "thứ bảy": ["thứ bảy", "thứ 7", "t7"],
    "thứ 7": ["thứ bảy", "thứ 7", "t7"],
    "t7": ["thứ bảy", "thứ 7", "t7"],

    # --- Chủ Nhật ---
    "chủ nhật": ["chủ nhật", "chúa nhật", "cn"],
    "cn": ["chủ nhật", "chúa nhật", "cn"],
    
    # ============================================
    # 3. BIẾN THỂ VỀ THỜI GIAN TƯƠNG ĐỐI
    # ============================================
    
    # --- Hôm nay ---
    "hôm nay": ["hôm nay", "nay", "ngày nay"],
    
    # --- Ngày mai ---
    "ngày mai": ["ngày mai", "mai"],
    
    # --- Hôm qua ---
    "hôm qua": ["hôm qua", "qua"],
    
    # --- Tuần ---
    "tuần này": ["tuần này", "tuần ni"],
    "tuần sau": ["tuần sau", "tuần tới"],
    "tuần trước": ["tuần trước", "tuần vừa rồi", "tuần qua"],
    
    # --- Tháng ---
    "tháng này": ["tháng này"],
    "tháng sau": ["tháng sau", "tháng tới"],
    "tháng trước": ["tháng trước", "tháng vừa rồi"],
    
    # --- Năm ---
    "năm nay": ["năm nay"],
    "năm sau": ["năm sau", "năm tới"],
    "năm trước": ["năm trước", "năm ngoái"],
    
    # ============================================
    # 4. BIẾN THỂ VỀ BUỔI TRONG NGÀY
    # ============================================
    "sáng": ["sáng", "buổi sáng"],
    "trưa": ["trưa", "buổi trưa"],
    "chiều": ["chiều", "buổi chiều"],
    "tối": ["tối", "buổi tối"],
    "đêm": ["đêm", "ban đêm", "khuya"],
    
    # ============================================
    # 5. BIẾN THỂ VỀ CÁC TỪ CHỈ HÀNH ĐỘNG/Ý ĐỊNH
    # ============================================
    
    # --- Thêm/Tạo ---
    "thêm": ["thêm", "tạo", "đặt", "lên lịch", "add", "create", "new"],
    "tạo": ["thêm", "tạo", "đặt", "lên lịch", "add", "create", "new"],
    "đặt": ["thêm", "tạo", "đặt", "lên lịch", "add", "create", "new"],
    
    # --- Sửa/Cập nhật ---
    "sửa": ["sửa", "chỉnh sửa", "cập nhật", "thay đổi", "update", "edit", "change"],
    "cập nhật": ["sửa", "chỉnh sửa", "cập nhật", "thay đổi", "update", "edit", "change"],
    "thay đổi": ["sửa", "chỉnh sửa", "cập nhật", "thay đổi", "update", "edit", "change"],
    
    # --- Xóa ---
    "xóa": ["xóa", "hủy", "bỏ", "gỡ", "remove", "delete", "cancel"],
    "hủy": ["xóa", "hủy", "bỏ", "gỡ", "remove", "delete", "cancel"],
    
    # --- Tìm kiếm/Xem ---
    "xem": ["xem", "tìm", "kiểm tra", "cho tôi biết", "liệt kê", "danh sách", "search", "find", "get", "list"],
    "tìm": ["xem", "tìm", "kiểm tra", "cho tôi biết", "liệt kê", "danh sách", "search", "find", "get", "list"],
    "kiểm tra": ["xem", "tìm", "kiểm tra", "cho tôi biết", "liệt kê", "danh sách", "search", "find", "get", "list"],
    
    # --- Nhắc nhở ---
    "nhắc": ["nhắc", "nhắc nhở", "nhớ", "reminder", "remind me"],
    
    # ============================================
    # 6. BIẾN THỂ VỀ CÁC DANH TỪ PHỔ BIẾN
    # ============================================
    "tất cả": ["tất cả", "hết", "toàn bộ", "all"],
    "thời tiết": ["thời tiết", "nhiệt độ", "trời", "weather"],
    "bác sĩ": ["bác sĩ", "bs"],
    "công ty": ["công ty", "cty"],
    "thành phố hồ chí minh": ["thành phố hồ chí minh", "tp hcm", "tphcm", "sài gòn", "sg"],
    "hà nội": ["hà nội", "hn"],
    
    # --- Lỗi chính tả và viết tắt phổ biến ---
    "ko": ["không"],
    "k": ["không"],
    "dc": ["được"],
    "j": ["gì"],
    "h": ["giờ"],
    "ng": ["người"],

    "họp": ["họp", "cuộc họp", "meeting"],
        "cuộc họp": ["họp", "cuộc họp", "meeting"],
        "meeting": ["họp", "cuộc họp", "meeting"],
        "sinh nhật": ["sinh nhật", "sn"],
        "sn": ["sinh nhật", "sn"],
        "khám sức khỏe": ["khám sức khỏe", "khám bệnh", "tái khám"],
        "khám bệnh": ["khám sức khỏe", "khám bệnh", "tái khám"],
        "đi thi": ["đi thi", "thi", "kiểm tra"],
        "kiểm tra": ["đi thi", "thi", "kiểm tra"],

}
    
    for keyword in keywords:
        keyword_lower = keyword.lower().strip()
        
        if keyword_lower in vietnamese_variants:
            # Add all variants
            expanded.extend(vietnamese_variants[keyword_lower])
            logger.info(f"🔄 Expanded keyword '{keyword}' → {vietnamese_variants[keyword_lower]}")
        else:
            # Keep original
            expanded.append(keyword)
    
    # Remove duplicates while preserving order
    seen = set()
    result = []
    for item in expanded:
        if item not in seen:
            seen.add(item)
            result.append(item)
    
    return result