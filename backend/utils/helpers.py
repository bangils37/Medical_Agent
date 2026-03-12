import re
import json
import logging

logger = logging.getLogger(__name__)

def extract_json(text: str) -> dict:
    """
    Trích xuất JSON từ một chuỗi văn bản bằng Regex.
    Vấp ngã 1: Regex này hơi thô sơ, có thể lỗi nếu có nhiều khối ngoặc nhọn.
    """
    try:
        # Tìm khối bắt đầu bằng { và kết thúc bằng }
        match = re.search(r'\{.*\}', text, re.DOTALL)
        if match:
            json_str = match.group(0)
            return json.loads(json_str)
        return {}
    except Exception as e:
        logger.error(f"Failed to extract JSON: {e}")
        return {}
