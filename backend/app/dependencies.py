# backend/app/dependencies.py
import json
from functools import lru_cache

from backend.app.core.session import SessionManager
from backend.config.constants import *
from backend.services.medical_workflow import MedicalWorkflowService
from backend.utils.data_mapper import save_data
from backend.utils.logging import get_logger
from backend.utils.timezone_utils import get_hanoi_datetime_iso

logger = get_logger(__name__)

@lru_cache(maxsize=1)
def get_medical_workflow_service() -> MedicalWorkflowService:
    """
    Get a singleton instance of the MedicalWorkflowService.
    This service uses the API Gateway pattern and has fallback capability.
    """
    return MedicalWorkflowService()


def load_data(file_path):
    """
    Thay thế hàm load_data để lấy dữ liệu từ API thay vì file.
    """
    # Đối với các loại dữ liệu khác (ghi chú, lịch sử chat), vẫn giữ file
    if os.path.exists(file_path):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if not isinstance(data, dict):
                    logger.warning(f"Dữ liệu trong {file_path} không phải từ điển. Khởi tạo lại.")
                    return {}
                return data
        except Exception as e:
            logger.error(f"Lỗi khi đọc {file_path}: {e}", exc_info=True)
            return {}
    return {}


@lru_cache(maxsize=1)
def get_session_mgr():
    return SessionManager()

@lru_cache(maxsize=1)
def get_chat_history():
    return load_data(CHAT_HISTORY_FILE)

def save_chat_history(app_user_id, messages, summary=None, session_id=None):
    """Lưu lịch sử chat cho app_user_id."""
    if not app_user_id: return

    if app_user_id not in get_chat_history() or not isinstance(get_chat_history()[app_user_id], list):
        get_chat_history()[app_user_id] = []

    history_entry = {
        "timestamp": get_hanoi_datetime_iso(),
        "messages": messages,
        "summary": summary or "",
        "session_id": session_id
    }

    get_chat_history()[app_user_id].insert(0, history_entry)

    max_history_per_member = 20
    if len(get_chat_history()[app_user_id]) > max_history_per_member:
        get_chat_history()[app_user_id] = get_chat_history()[app_user_id][:max_history_per_member]

    if not save_data(CHAT_HISTORY_FILE, get_chat_history()):
        logger.error(f"Lưu lịch sử chat cho member {app_user_id} thất bại.")


