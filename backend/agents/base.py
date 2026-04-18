from abc import ABC, abstractmethod
from typing import List, Dict, Any
from backend.app.core.state import HouseholdState

class SubAgent(ABC):
    """
    Lớp cơ sở cho mọi Agent trong hệ thống mới.
    """
    name: str
    include_in_graph: bool = False

    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    async def arun(self, state: HouseholdState) -> Dict[str, Any]:
        """
        Phương thức chính để chạy agent.
        """
        pass

    def tools(self) -> List:
        """
        Lấy danh sách các tools của agent này.
        """
        # Placeholder cho logic load tools sau này
        return []
