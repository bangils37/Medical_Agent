from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Callable
from backend.app.core.state import HouseholdState

class SubAgent(ABC):
    """
    Lớp cơ sở cho mọi Agent trong hệ thống mới.
    """
    name: str
    include_in_graph: bool = False

    def __init__(self, name: str, tools: Optional[List[Callable]] = None):
        self.name = name
        self._tools = tools or []

    @abstractmethod
    async def arun(self, state: HouseholdState) -> Dict[str, Any]:
        """
        Phương thức chính để chạy agent.
        """
        pass

    def get_tools(self) -> List[Callable]:
        """
        Lấy danh sách các tools đã được inject.
        """
        return self._tools
