import logging
import json
from typing import Dict, List, Optional, Any, Union

from backend.services.base_api_service import BaseApiService
from backend.services.medical_workflow.dtos import AppUserDTO, EventDTO, BaseEventDTO, MedicalMemberDTO
from backend.services.medical_workflow.abstract_medical_workflow_service import AbstractMedicalWorkflowService

logger = logging.getLogger(__name__)

class APIMedicalWorkflowService(BaseApiService, AbstractMedicalWorkflowService):
    """
    Direct implementation of MedicalWorkflowService that interacts with the external API.
    Consolidates logic from previous adapters (Medical, Event, AppUser).
    """

    def __init__(self, base_url: str, username: Optional[str] = None, password: Optional[str] = None):
        """Initialize the API Medical Service"""
        BaseApiService.__init__(self, "medical_api", base_url, username, password)
        # Simple local cache for user data to avoid redundant slow API calls
        self._user_data_cache: Dict[int, AppUserDTO] = {}
        logger.info(f"Initialized API Medical Service with base_url: {base_url}")

    # -----------------------
    # Helper methods (from adapters)
    # -----------------------
    @staticmethod
    def _to_member_dto(obj: Any) -> MedicalMemberDTO:
        return MedicalMemberDTO.from_dict(obj or {})

    @staticmethod
    def _normalize_member_list(items: Any) -> List[MedicalMemberDTO]:
        if not items: return []
        if isinstance(items, list):
            return [APIMedicalWorkflowService._to_member_dto(it) for it in items]
        return [APIMedicalWorkflowService._to_member_dto(items)]

    @staticmethod
    def _to_app_user_dto(obj: Any) -> AppUserDTO:
        return AppUserDTO.from_dict(obj or {})

    @staticmethod
    def _normalize_app_user_list(items: Any) -> List[AppUserDTO]:
        if not items: return []
        if isinstance(items, list):
            result = []
            for it in items:
                if isinstance(it, dict) and "member" in it:
                    result.append(APIMedicalWorkflowService._to_app_user_dto(it.get("member")))
                else:
                    result.append(APIMedicalWorkflowService._to_app_user_dto(it))
            return result
        return [APIMedicalWorkflowService._to_app_user_dto(items)]

    @staticmethod
    def _to_event_dto(obj: Any) -> EventDTO:
        return EventDTO.from_dict(obj or {})

    @staticmethod
    def _to_base_event_dto(obj: Any) -> BaseEventDTO:
        return BaseEventDTO.from_dict(obj or {})

    @staticmethod
    def _normalize_event_list(items: Any) -> List[EventDTO]:
        if not items: return []
        if isinstance(items, list):
            return [APIMedicalWorkflowService._to_event_dto(it) for it in items]
        return [APIMedicalWorkflowService._to_event_dto(items)]

    # -----------------------
    # Medical members
    # -----------------------
    async def get_all_medical_members(self) -> List[MedicalMemberDTO]:
        try:
            response = await self._request("GET", "/api/medical-members")
            data = self._handle_response(response, "Failed to get all medical members")
            return self._normalize_member_list(self._unwrap_data(data))
        except Exception as e:
            logger.error(f"Error getting medical members: {e}")
            return []

    async def get_medical_members(self, medical_id: int) -> List[AppUserDTO]:
        try:
            response = await self._request("GET", f"/api/medical-members/medical/{medical_id}")
            data = self._handle_response(response, f"Failed to get members for medical {medical_id}")
            return self._normalize_app_user_list(self._unwrap_data(data))
        except Exception as e:
            logger.error(f"Error getting medical members for {medical_id}: {e}")
            return []

    async def add_medical_member(self, member_data: Union[AppUserDTO, Dict], medical_id: int) -> bool:
        try:
            url = "/api/medical-members/add"
            params = {"medicalId": medical_id}
            
            if isinstance(member_data, dict) and "member" in member_data:
                member_payload = dict(member_data.get("member") or {})
            else:
                member_payload = APIMedicalWorkflowService._to_app_user_dto(member_data).to_dict()

            response = await self._request("POST", url, json=member_payload, params=params)
            data = self._handle_response(response, "Failed to add medical member")
            return self._is_success_envelope(data)
        except Exception as e:
            logger.error(f"Error adding medical member: {e}")
            return False

    async def update_medical_member(self, app_user_id: int, member_data: Union[AppUserDTO, Dict], medical_id: Optional[int] = None) -> bool:
        try:
            app_user = self._to_app_user_dto(member_data)
            response = await self._request("PUT", f"/api/app-users/{app_user_id}", json=app_user.to_dict(False))
            data = self._handle_response(response, f"Failed to update user {app_user_id}")
            return self._is_success_envelope(data)
        except Exception as e:
            logger.error(f"Error updating medical member: {e}")
            return False

    async def delete_medical_member(self, app_user_id: int, medical_id: int) -> bool:
        try:
            # First find the membership ID
            response = await self._request("GET", "/api/medical-members", params={"medicalId.equals": medical_id, "memberId.equals": app_user_id})
            members_data = self._handle_response(response, "Failed to find membership")
            members = self._normalize_member_list(self._unwrap_data(members_data))
            
            is_ok = True
            for member in members:
                del_response = await self._request("DELETE", f"/api/medical-members/{member.id}")
                del_data = self._handle_response(del_response, f"Failed to delete membership {member.id}")
                is_ok = is_ok and self._is_success_envelope(del_data)
            
            return is_ok
        except Exception as e:
            logger.error(f"Error deleting medical member: {e}")
            return False

    # -----------------------
    # Events
    # -----------------------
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
        try:
            query_params = {}
            # Map parameters to API query parameters
            mapping = {
                "event_id": "id.equals", 
                "app_user_id": "appUserId.equals", 
                "medical_id": "medicalId.equals", 
                "status": "status.equals",
                "category": "category.equals", 
                "repeat_type": "repeatType.equals",
                "title_contains": "title.contains", 
                "start_date_gte": "startDate.greaterThanOrEqual",
                "start_date_lte": "startDate.lessThanOrEqual", 
                "start_date_lt": "startDate.lessThan"
            }
            
            # Use locals() or a manual dict to get the values
            args = locals()
            for key, api_key in mapping.items():
                if args.get(key) is not None:
                    query_params[api_key] = args[key]
            
            query_params["page"] = page
            query_params["size"] = size
            if sort: 
                query_params["sort"] = sort

            response = await self._request("GET", "/api/events", params=query_params)
            data = self._handle_response(response, "Failed to get events")
            return self._normalize_event_list(self._unwrap_data(data))
        except Exception as e:
            logger.error(f"Error getting events: {e}")
            return []
    async def get_events_with_query_params(self, query_params: Dict[str, Any]) -> List[EventDTO]:
        try:
            response = await self._request("GET", "/api/events", params=query_params)
            data = self._handle_response(response, "Failed to get events with query params")
            return self._normalize_event_list(self._unwrap_data(data))
        except Exception as e:
            logger.error(f"Error getting events with query params: {e}")
            return []

    async def get_event_app_data(self, event_id: int) -> BaseEventDTO:
        try:
            response = await self._request("GET", f"/api/events/{event_id}")
            data = self._handle_response(response, f"Failed to get event app data {event_id}")
            return self._to_base_event_dto(self._unwrap_data(data))
        except Exception as e:
            logger.error(f"Error getting event app data: {e}")
            return BaseEventDTO()

    async def get_event_data(self, event_id: int) -> EventDTO:
        try:
            response = await self._request("GET", f"/api/events/{event_id}")
            data = self._handle_response(response, f"Failed to get event {event_id}")
            return self._to_event_dto(self._unwrap_data(data))
        except Exception as e:
            logger.error(f"Error getting event data: {e}")
            return EventDTO()

    async def add_event(self, event_data: EventDTO) -> bool:
        try:
            payload = event_data.to_dict(True) if isinstance(event_data, EventDTO) else event_data
            if "id" in payload: del payload["id"]
            response = await self._request("POST", "/api/events", json=payload)
            data = self._handle_response(response, "Failed to add event")
            return self._is_success_envelope(data)
        except Exception as e:
            logger.error(f"Error adding event: {e}")
            return False

    async def update_event(self, event_id: int, event_data: EventDTO) -> bool:
        try:
            payload = event_data.to_dict(True) if isinstance(event_data, EventDTO) else event_data
            payload["id"] = event_id
            response = await self._request("PATCH", f"/api/events/{event_id}", json=payload)
            data = self._handle_response(response, f"Failed to update event {event_id}")
            return self._is_success_envelope(data)
        except Exception as e:
            logger.error(f"Error updating event: {e}")
            return False

    async def delete_event(self, event_id: int) -> bool:
        try:
            response = await self._request("DELETE", f"/api/events/{event_id}")
            data = self._handle_response(response, f"Failed to delete event {event_id}")
            return self._is_success_envelope(data)
        except Exception as e:
            logger.error(f"Error deleting event: {e}")
            return False

    # -----------------------
    # Users
    # -----------------------
    async def get_user_data(self, app_user_id: int) -> AppUserDTO:
        # Return from cache if available
        if app_user_id in self._user_data_cache:
            # logger.debug(f"Returning cached user data for {app_user_id}")
            return self._user_data_cache[app_user_id]

        try:
            response = await self._request("GET", f"/api/app-users/{app_user_id}")
            data = self._handle_response(response, f"Failed to get user {app_user_id}")
            dto = self._to_app_user_dto(self._unwrap_data(data))
            
            # Save to cache
            if dto and getattr(dto, "id", None):
                self._user_data_cache[app_user_id] = dto
                
            return dto
        except Exception as e:
            logger.error(f"Error getting user data: {e}")
            return AppUserDTO()

    async def delete_user_data(self, app_user_id: int) -> bool:
        try:
            response = await self._request("DELETE", f"/api/app-users/{app_user_id}")
            data = self._handle_response(response, f"Failed to delete user {app_user_id}")
            return self._is_success_envelope(data)
        except Exception as e:
            logger.error(f"Error deleting user data: {e}")
            return False



