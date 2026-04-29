# backend/utils/logging.py

import logging
import os.path
import sys
from logging.handlers import RotatingFileHandler

from backend.config.constants import get_root_path


def setup_logging():
    """
    Thiết lập logger toàn cục:
      - Console handler với màu sắc (nếu cần)
      - File handler (rotating)
      - Định dạng: timestamp, level, module, message
    """
    # log_level = logging.DEBUG if settings.DEBUG else logging.INFO

    # logging.getLogger("uvicorn").setLevel(logging.CRITICAL)
    # logging.getLogger("uvicorn.access").disabled = True
    # logging.getLogger("uvicorn.error").disabled = True
    # logging.getLogger("fastapi").disabled = True

    # uvicorn_error = logging.getLogger("uvicorn.error")
    # uvicorn_error.disabled = True
    # uvicorn_access = logging.getLogger("uvicorn.access")
    # uvicorn_access.disabled = True

    log_level = logging.INFO
    formatter = logging.Formatter(
        "%(asctime)s %(levelname)-8s [%(name)s:%(lineno)d] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    root = logging.getLogger()
    root.setLevel(log_level)

    # Remove all handlers before adding new ones to avoid duplicate logs
    if root.hasHandlers():
        root.handlers.clear()

    # Console handler
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(log_level)
    ch.setFormatter(formatter)
    root.addHandler(ch)

    # File handler
    fh = RotatingFileHandler(
        filename=os.path.join(get_root_path(), "logs", "backend.log"),
        maxBytes=5*1024*1024,
        backupCount=3,
        encoding="utf-8"
    )
    fh.setLevel(log_level)
    fh.setFormatter(formatter)
    root.addHandler(fh)

def get_logger(name: str):
    """
    Lấy logger cho một module theo tên.
    Đảm bảo chạy setup_logging() một lần trước khi gọi get_logger.
    """
    return logging.getLogger(name)