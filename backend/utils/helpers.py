import re
import json
import logging

logger = logging.getLogger(__name__)

def extract_json(text: str) -> dict:
    """
    Trích xuất JSON từ một chuỗi văn bản một cách mạnh mẽ hơn.
    Xử lý cả trường hợp LLM trả về markdown code blocks ```json ... ```
    """
    try:
        # 1. Thử xóa markdown blocks nếu có
        clean_text = re.sub(r'```json\s*|\s*```', '', text).strip()
        
        # 2. Tìm khối JSON đầu tiên và cuối cùng
        # Tìm dấu { đầu tiên và } cuối cùng
        start = clean_text.find('{')
        end = clean_text.rfind('}')
        
        if start != -1 and end != -1:
            json_str = clean_text[start:end+1]
            return json.loads(json_str)
            
        # 3. Fallback: Nếu không tìm thấy {}, thử parse toàn bộ (đề phòng)
        return json.loads(clean_text)
    except Exception as e:
        logger.error(f"Robust JSON extraction failed. Input: {text[:100]}... Error: {e}")
        return {}
