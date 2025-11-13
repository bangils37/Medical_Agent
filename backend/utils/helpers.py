import asyncio
import logging
import functools
from typing import Callable, Any

logger = logging.getLogger(__name__)

def retry_with_backoff(retries: int = 3, backoff_in_seconds: float = 1.0):
    """
    Decorator thực hiện retry với exponential backoff.
    Giải quyết vấn đề Rate Limit (Vấp ngã 2).
    """
    def decorator(func: Callable):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            x = 0
            while True:
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    # Kiểm tra xem có phải lỗi rate limit (429) không
                    # Hoặc các lỗi mạng tạm thời khác
                    if x == retries:
                        logger.error(f"Failed after {retries} retries: {e}")
                        raise
                    
                    sleep_time = (backoff_in_seconds * (2 ** x))
                    logger.warning(f"Retry {x+1}/{retries} after {sleep_time}s due to error: {e}")
                    await asyncio.sleep(sleep_time)
                    x += 1
        return wrapper
    return decorator

# TODO: Di chuyển các helper khác vào đây
