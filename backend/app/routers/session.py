from fastapi import APIRouter, HTTPException

from backend.app.dependencies import get_session_mgr, get_chat_history, get_medical_workflow_service
import uuid
from backend.utils.logging import get_logger
logger = get_logger(__name__)

router = APIRouter()

# --- Session Management ---
@router.post("/session")
async def create_session():
    session_id = str(uuid.uuid4())
    get_session_mgr().get_session(session_id) # Creates if not exists
    return {"session_id": session_id}


@router.delete("/session/{session_id}")
async def delete_session(session_id: str):
    if get_session_mgr().delete_session(session_id):
        return {"status": "success", "message": f"Đã xóa session {session_id}"}
    raise HTTPException(status_code=404, detail="Session không tồn tại")


@router.get("/sessions")
async def list_sessions():
    sessions_info = {}
    for session_id, session_data in get_session_mgr().sessions.items():
        sessions_info[session_id] = {
            "created_at": session_data.get("created_at"),
            "last_updated": session_data.get("last_updated"),
            "app_user_id": session_data.get("current_member"),
            "message_count": len(session_data.get("messages", [])),
        }
    sorted_sessions = sorted(sessions_info.items(), key=lambda item: item[1].get('last_updated', ''), reverse=True)
    return dict(sorted_sessions)


@router.delete("/cleanup_sessions")
async def cleanup_old_sessions_endpoint(days: int = 30):
    try:
         get_session_mgr().cleanup_old_sessions(days_threshold=days)
         return {"status": "success", "message": f"Đã bắt đầu dọn dẹp sessions không hoạt động trên {days} ngày"}
    except Exception as e:
         logger.error(f"Lỗi khi dọn dẹp session: {e}", exc_info=True)
         raise HTTPException(status_code=500, detail=f"Lỗi dọn dẹp session: {str(e)}")


# --- Chat History ---
@router.get("/chat_history/{app_user_id}")
async def get_member_chat_history(app_user_id: str):
    """Lấy lịch sử chat của một thành viên."""
    if app_user_id in get_chat_history():
        return get_chat_history()[app_user_id][:10]
    return []


@router.get("/chat_history/session/{session_id}")
async def get_session_chat_history(session_id: str):
    """Lấy lịch sử chat theo session_id (có thể chậm)."""
    # Get medical members using the new, more efficient function - do this once outside the loop
    medical_workflow_service = get_medical_workflow_service()

    session_chats = []
    for app_user_id, histories in get_chat_history().items():
        for history in histories:
            if history.get("session_id") == session_id:
                history_with_member = history.copy()
                history_with_member["app_user_id"] = app_user_id
                history_with_member["member_name"] = (await medical_workflow_service.get_user_data(app_user_id=app_user_id)).get("fullName", None)
                session_chats.append(history_with_member)
                break
    session_chats.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    return session_chats


