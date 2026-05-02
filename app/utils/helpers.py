import time
import functools
from app.core.logging import get_logger

logger = get_logger("timer")

def time_function(func):
    """
    Decorator that prints/logs the execution time of a function.
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        duration_ms = (time.perf_counter() - start) * 1000
        logger.info(f"Function {func.__name__} executed in {duration_ms:.2f} ms")
        return result
    return wrapper
