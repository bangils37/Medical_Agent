import logging
import sys

def setup_logging(level=logging.INFO):
    """
    Cấu hình logging cơ bản cho toàn bộ ứng dụng.
    """
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )
    
def get_logger(name):
    return logging.getLogger(name)
