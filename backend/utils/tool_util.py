from typing import Callable, List, Optional, Dict, Any
from backend.utils.logging import get_logger

logger = get_logger(__name__)

# Danh sách lưu trữ thông tin các tool được đăng ký trong hệ thống
TOOL_REGISTRY: Dict[str, Dict[str, Any]] = {}

def get_public_tools():
    """
    Lấy danh sách tất cả các tool công khai (public tools) cùng với mô tả của chúng.
    
    Returns:
        List[Dict]: Danh sách các tool bao gồm name, func (callable) và description.
    """
    logger.debug("Đang lấy danh sách các tool public")
    public = []
    for name, meta in TOOL_REGISTRY.items():
        if meta.get("public", False):
            public.append({
                "name": name,
                "func": meta["callable"],
                "description": getattr(meta["callable"], "__doc__", "").strip()
            })
    logger.info(f"Đã lấy {len(public)} tool public")
    return public

def get_public_tools_from_names(tool_names: list):
    """
    Lấy danh sách các tool công khai dựa trên tên được cung cấp.
    
    Args:
        tool_names (list): Danh sách tên các tool cần lấy.
        
    Returns:
        List[Callable]: Danh sách các hàm thực thi của tool.
    """
    logger.debug(f"Đang lấy các tool public từ danh sách tên: {tool_names}")
    public = []
    for name, meta in TOOL_REGISTRY.items():
        if meta.get("public", False) and name in tool_names:
            public.append(meta["callable"])
    logger.info(f"Đã lấy {len(public)} tool public từ danh sách tên")
    return public