import datetime
import pytz
from backend.utils.logging import get_logger

logger = get_logger(__name__)

def get_hanoi_timezone():
    """Lấy múi giờ Hà Nội."""
    return pytz.timezone('Asia/Ho_Chi_Minh')

def get_hanoi_now():
    """Lấy thời gian hiện tại theo múi giờ Hà Nội."""
    return datetime.datetime.now(get_hanoi_timezone())

def get_hanoi_date_string():
    """Lấy chuỗi ngày hiện tại theo múi giờ Hà Nội (YYYY-MM-DD)."""
    return get_hanoi_now().strftime("%Y-%m-%d")

def get_hanoi_datetime_iso():
    """Lấy datetime hiện tại theo định dạng ISO cho múi giờ Hà Nội."""
    return get_hanoi_now().isoformat()

def get_hanoi_timestamp():
    """Lấy Unix timestamp hiện tại."""
    return int(get_hanoi_now().timestamp())
