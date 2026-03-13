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

def safe_parse_json(text: str, default: dict = None) -> dict:
    """
    Parse JSON an toàn, trả về giá trị mặc định nếu lỗi.
    """
    if default is None:
        default = {}
    try:
        return json.loads(text)
    except:
        return default

def format_json_log(data: dict) -> str:
    """
    Định dạng JSON để ghi log cho đẹp.
    """
    return json.dumps(data, indent=2, ensure_ascii=False)
