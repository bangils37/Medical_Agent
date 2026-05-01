import abc
from typing import Dict, List, Optional, Any, Union

from backend.services.medical_workflow.dtos import AppUserDTO, EventDTO, BaseEventDTO, MedicalMemberDTO


class AbstractMedicalWorkflowService(abc.ABC):
    """
    Abstract class defining the interface for medical workflow services.
    This allows for different implementations (API-based, local fallback, etc.)
    """

    @abc.abstractmethod
    async def get_all_medical_members(self) -> List[MedicalMemberDTO]:
        pass
    
    @abc.abstractmethod
    async def get_medical_members(self, medical_id: int) -> List[AppUserDTO]:
        """Lấy danh sách thành viên y tế"""
        pass
    
    @abc.abstractmethod
    async def add_medical_member(self, member_data: Union[AppUserDTO, Dict], medical_id: int) -> bool:
        """Thêm thành viên y tế"""
        pass
    
    @abc.abstractmethod
    async def update_medical_member(self, app_user_id: int, member_data: Union[AppUserDTO, Dict], medical_id: Optional[int] = None) -> bool:
        """Cập nhật thành viên y tế"""
        pass
    
    @abc.abstractmethod
    async def delete_medical_member(self, app_user_id: int, medical_id: int) -> bool:
        """Xóa thành viên y tế"""
        pass
    
    @abc.abstractmethod
    async def get_events(self,
                         event_id: Optional[int] = None,
                         app_user_id: Optional[int] = None,
                         medical_id: Optional[int] = None,
                         status: Optional[int] = None,
                         category: Optional[str] = None,
                         repeat_type: Optional[str] = None,
                         title_contains: Optional[str] = None,
                         start_date_gte: Optional[str] = None,
                         start_date_lte: Optional[str] = None,
                         start_date_lt: Optional[str] = None,
                         page: int = 0,
                         size: int = 10,
                         sort: Optional[List[str]] = None) -> List[EventDTO]:
        pass

    @abc.abstractmethod
    async def get_events_with_query_params(self, query_params: Dict[str, Any]) -> List[EventDTO]:
        pass

    @abc.abstractmethod
    async def get_event_data(self, event_id: Optional[int] = None) -> EventDTO:
        pass

    @abc.abstractmethod
    async def get_event_app_data(self, event_id: Optional[int] = None) -> BaseEventDTO:
        pass

    @abc.abstractmethod
    async def add_event(self, event_data: EventDTO) -> bool:
        """Thêm sự kiện mới"""
        pass
    
    @abc.abstractmethod
    async def update_event(self, event_id: int, event_data: EventDTO) -> bool:
        """Cập nhật sự kiện"""
        pass
    
    @abc.abstractmethod
    async def delete_event(self, event_id: int) -> bool:
        """Xóa sự kiện"""
        pass

    @abc.abstractmethod
    async def get_user_data(self, app_user_id: int) -> AppUserDTO:
        pass

    @abc.abstractmethod
    async def delete_user_data(self, app_user_id: int) -> bool:
        pass




