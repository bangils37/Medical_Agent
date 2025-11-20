import tiktoken
import logging

logger = logging.getLogger(__name__)

def count_tokens(text: str, model_name: str = "gpt-4o") -> int:
    """
    Đếm số lượng tokens trong một chuỗi văn bản.
    Giải quyết Vấp ngã 3 (đếm chính xác thay vì dùng độ dài ký tự).
    """
    try:
        # GPT-4o dùng encoding o200k_base, nhưng tiktoken đôi khi yêu cầu mapping
        if model_name.startswith("gpt-4"):
            encoding = tiktoken.encoding_for_model("gpt-4")
        elif model_name.startswith("gpt-3.5"):
            encoding = tiktoken.encoding_for_model("gpt-3.5-turbo")
        else:
            encoding = tiktoken.get_encoding("cl100k_base")
            
        return len(encoding.encode(text))
    except Exception as e:
        logger.error(f"Error counting tokens: {e}")
        # Fallback naive: 1 token ~= 4 characters
        return len(text) // 4
