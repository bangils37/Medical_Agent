import asyncio
import logging
import threading
import time
from typing import Dict, List, Optional, Any, cast

from backend.services.medical_workflow.dtos import EventDTO, AppUserDTO
from backend.config.constants import MEDICAL_DATA_FILE, EVENTS_DATA_FILE
from backend.services.medical_workflow.api_medical_workflow_service import APIMedicalWorkflowService
from backend.services.medical_workflow.fallback_medical_workflow_service import FallbackMedicalWorkflowService
from backend.services.medical_workflow.medical_workflow_service_factory import MedicalWorkflowServiceFactory

logger = logging.getLogger(__name__)

class MedicalWorkflowService:
    """
    Main MedicalWorkflowService class that uses the factory to get the appropriate implementation
    and handles switching between API and fallback implementations.

    Features:
    - Automatic switching between API and fallback implementations
    - Data synchronization between API and fallback
    - Periodic checking for API availability
    - Applying pending changes to API when it becomes available again
    """

    # Time between API availability checks (in seconds)
    API_CHECK_INTERVAL = 60

    def __init__(self):
        """Initialize the MedicalWorkflowService with fallback implementation by default"""
        self.use_fallback = True
        self._service = MedicalWorkflowServiceFactory.create_service(self.use_fallback)

        # Periodic sync disabled (family removal)
        # self._sync_task = asyncio.create_task(self._periodic_sync())
        # Track last sync times
        self._last_sync_time = {
            MEDICAL_DATA_FILE: 0,
            EVENTS_DATA_FILE: 0
        }

        # Track last API check time
        self._last_api_check_time = 0

        # Flag to indicate if we should try to switch back to API
        self._api_unavailable = False

        logger.info("Initialized MedicalWorkflowService with data synchronization")

    async def _switch_to_fallback(self):
        """
        Switch to fallback implementation if not already using it.
        Synchronize data from API to fallback if possible.
        """
        if not self.use_fallback:
            logger.info("Switching to fallback implementation")

            # Get data from API before switching if possible
            try:
                # Get current API service
                api_service = cast(APIMedicalWorkflowService, self._service)

                # Get medical members from API
                medical_members = await api_service.get_all_medical_members()

                # Get events from API
                events = await api_service.get_events(None)

                # Switch to fallback
                self.use_fallback = True
                self._service = MedicalWorkflowServiceFactory.create_service(self.use_fallback)
                self._api_unavailable = True

                # Synchronize data to fallback
                fallback_service = cast(FallbackMedicalWorkflowService, self._service)

                # Sync medical members
                await fallback_service.sync_from_api(MEDICAL_DATA_FILE, medical_members)
                self._last_sync_time[MEDICAL_DATA_FILE] = time.time_ns()

                # Sync events
                await fallback_service.sync_from_api(EVENTS_DATA_FILE, events)
                self._last_sync_time[EVENTS_DATA_FILE] = time.time_ns()

                logger.info("Successfully synchronized data from API to fallback")

            except Exception as e:
                logger.error(f"Failed to synchronize data from API to fallback: {e}")
                # Just switch to fallback without syncing
                self.use_fallback = True
                self._service = MedicalWorkflowServiceFactory.create_service(self.use_fallback)
                self._api_unavailable = True

    async def _try_switch_to_api(self):
        """
        Check if API is available and switch back to it if possible.
        """
        current_time = time.time()
        if current_time - self._last_api_check_time < self.API_CHECK_INTERVAL:
            return False

        logger.info("API is disabled (forced fallback)")
        self._last_api_check_time = current_time
        return False

        # Create a temporary API service to check availability
        temp_api_service = MedicalWorkflowServiceFactory.get_api_service()

        try:
            # Try a simple operation to check if API is available
            await temp_api_service.get_all_medical_members()

            logger.info("API is available again, switching back")

            # Get current fallback service
            fallback_service = cast(FallbackMedicalWorkflowService, self._service)

            # Check if there are pending changes
            has_pending = await fallback_service.has_pending_changes()

            if has_pending:
                logger.info("Applying pending changes to API")

                # Apply pending changes for medical members
                await self._apply_pending_changes_to_api(temp_api_service, fallback_service, MEDICAL_DATA_FILE)

                # Apply pending changes for events
                await self._apply_pending_changes_to_api(temp_api_service, fallback_service, EVENTS_DATA_FILE)

            # Switch to API
            self.use_fallback = False
            self._service = temp_api_service
            self._api_unavailable = False

            logger.info("Successfully switched back to API implementation")
            return True

        except Exception as e:
            logger.warning(f"API is still unavailable: {e}")
            return False

    async def _apply_pending_changes_to_api(self, api_service: APIMedicalWorkflowService, 
                                           fallback_service: FallbackMedicalWorkflowService, 
                                           file_path: str):
        """
        Apply pending changes from fallback to API.

        Args:
            api_service: The API service to apply changes to
            fallback_service: The fallback service to get changes from
            file_path: The file path to get changes for
        """
        try:
            # Get pending changes
            new_or_updated, deleted = await fallback_service.get_pending_changes(file_path)

            if not new_or_updated and not deleted:
                logger.info(f"No pending changes for {file_path}")
                return

            logger.info(f"Applying {len(new_or_updated)} new/updated items and {len(deleted)} deleted items for {file_path}")

            # Apply changes based on file type
            if file_path == MEDICAL_DATA_FILE:
                # Apply medical member changes
                for medical_member in new_or_updated:
                    medical_info = medical_member.get("medical", {})
                    medical_id = medical_info.get("id")
                    member = medical_member.get("member", {})
                    member_id = member.get("id")
                    if member_id:
                        # Update existing member
                        await api_service.update_medical_member(member_id, member)
                    elif medical_id:
                        # Add new member
                        await api_service.add_medical_member(AppUserDTO.from_dict(member), medical_id=medical_id)

                # Apply deletions
                for medical_member_id in deleted:
                    # await api_service.delete_medical_member(int(member_id))
                    # delete medical_member using medical_member_id
                    pass

            else:  # EVENTS_DATA_FILE
                # Apply event changes
                for event in new_or_updated:
                    event_id = event.get("id")
                    if event_id:
                        # Update existing event
                        await api_service.update_event(event_id, EventDTO.from_dict(event))
                    else:
                        # Add new event
                        await api_service.add_event(EventDTO.from_dict(event))

                # Apply deletions
                for event_id in deleted:
                    await api_service.delete_event(int(event_id))

            # Mark changes as synced
            await fallback_service.mark_changes_synced(file_path)

            logger.info(f"Successfully applied pending changes for {file_path}")

        except Exception as e:
            logger.error(f"Error applying pending changes for {file_path}: {e}")
            # Don't mark as synced so we can try again later

    async def get_user_data(self, app_user_id: int) -> AppUserDTO:
        """Lấy danh sách thành viên y tế"""
        # Try to switch back to API if we're in fallback mode
        if self.use_fallback:
            await self._try_switch_to_api()

        try:
            return await self._service.get_user_data(app_user_id)
        except Exception as e:
            logger.error(f"Error getting medical members: {e}")
            await self._switch_to_fallback()
            return await self._service.get_user_data(app_user_id)

    async def get_event_data(self,
                             event_id: int) -> EventDTO:
        """Lấy danh sách thành viên y tế"""
        # Try to switch back to API if we're in fallback mode
        if self.use_fallback:
            await self._try_switch_to_api()

        try:
            return await self._service.get_event_data(event_id)
        except Exception as e:
            logger.error(f"Error getting medical members: {e}")
            await self._switch_to_fallback()
            return await self._service.get_event_data(event_id)

    async def get_medical_members(self, medical_id: int) -> list[AppUserDTO]:
        """Lấy danh sách thành viên y tế"""
        # Try to switch back to API if we're in fallback mode
        if self.use_fallback:
            await self._try_switch_to_api()

        with log_timing(logger, "MedicalWorkflowService.get_medical_members", 
                        extra_fields={"medical_id": medical_id, "use_fallback": self.use_fallback}):
            try:
                return await self._service.get_medical_members(medical_id)
            except Exception as e:
                logger.error(f"Error getting medical members: {e}")
                await self._switch_to_fallback()
                return await self._service.get_medical_members(medical_id)

    async def add_medical_member(self, member_data: Dict, medical_id: int) -> bool:
        """Thêm thành viên y tế"""
        # Try to switch back to API if we're in fallback mode
        if self.use_fallback:
            await self._try_switch_to_api()

        try:
            return await self._service.add_medical_member(member_data, medical_id)
        except Exception as e:
            logger.error(f"Error adding medical member: {e}")
            await self._switch_to_fallback()
            return await self._service.add_medical_member(member_data, medical_id)

    async def update_medical_member(self, app_user_id: int, member_data: Dict) -> bool:
        """Cập nhật thành viên y tế"""
        # Try to switch back to API if we're in fallback mode
        if self.use_fallback:
            await self._try_switch_to_api()

        try:
            return await self._service.update_medical_member(app_user_id, member_data)
        except Exception as e:
            logger.error(f"Error updating medical member {app_user_id}: {e}")
            await self._switch_to_fallback()
            return await self._service.update_medical_member(app_user_id, member_data)

    async def delete_medical_member(self, app_user_id: int, medical_id: int) -> bool:
        """Xóa thành viên y tế"""
        # Try to switch back to API if we're in fallback mode
        if self.use_fallback:
            await self._try_switch_to_api()

        try:
            return await self._service.delete_medical_member(app_user_id, medical_id)
        except Exception as e:
            logger.error(f"Error deleting medical member app_user_id={app_user_id}, medical_id={medical_id}: {e}")
            await self._switch_to_fallback()
            return await self._service.delete_medical_member(app_user_id, medical_id)

    async def get_events(self, event_id: Optional[int] = None,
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
                         sort: Optional[List[str]] = None) -> list[EventDTO]:
        # Try to switch back to API if we're in fallback mode
        if self.use_fallback:
            await self._try_switch_to_api()

        try:
            return await self._service.get_events(event_id, app_user_id, medical_id, status, category, repeat_type, title_contains, start_date_gte, start_date_lte, start_date_lt, page, size, sort)
        except Exception as e:
            logger.error(f"Error getting events: {e}")
            await self._switch_to_fallback()
            return await self._service.get_events(event_id, app_user_id, medical_id, status, category, repeat_type, title_contains, start_date_gte, start_date_lte, start_date_lt, page, size, sort)

    async def get_events_with_query_params(self, query_params: Dict[str, Any]) -> List[EventDTO]:
        # Try to switch back to API if we're in fallback mode
        if self.use_fallback:
            await self._try_switch_to_api()

        try:
            return await self._service.get_events_with_query_params(query_params)
        except Exception as e:
            logger.error(f"Error getting events with query params: {e}")
            await self._switch_to_fallback()
            return await self._service.get_events_with_query_params(query_params)


    async def add_event(self, event_data: EventDTO) -> bool:
        """Thêm sự kiện mới"""
        # Try to switch back to API if we're in fallback mode
        if self.use_fallback:
            await self._try_switch_to_api()

        try:
            return await self._service.add_event(event_data)
        except Exception as e:
            logger.error(f"Error adding event: {e}")
            await self._switch_to_fallback()
            return await self._service.add_event(event_data)

    async def update_event(self, event_id: int, event_data: EventDTO) -> bool:
        """Cập nhật sự kiện"""
        # Try to switch back to API if we're in fallback mode
        if self.use_fallback:
            await self._try_switch_to_api()

        try:
            return await self._service.update_event(event_id, event_data)
        except Exception as e:
            logger.error(f"Error updating event {event_id}: {e}")
            await self._switch_to_fallback()
            return await self._service.update_event(event_id, event_data)

    async def delete_event(self, event_id: int) -> bool:
        """Xóa sự kiện"""
        # Try to switch back to API if we're in fallback mode
        if self.use_fallback:
            await self._try_switch_to_api()

        try:
            return await self._service.delete_event(event_id)
        except Exception as e:
            logger.error(f"Error deleting event {event_id}: {e}")
            await self._switch_to_fallback()
            return await self._service.delete_event(event_id)

    async def force_fallback(self, use_fallback: bool = True):
        """
        Force the service to use fallback implementation.
        This is useful for testing or when you know the API is not available.

        If switching to fallback, this will attempt to synchronize data from API first.
        If switching to API, this will attempt to apply pending changes from fallback.

        Args:
            use_fallback: If True, use fallback implementation. If False, use API implementation.
        """
        if self.use_fallback != use_fallback:
            if use_fallback:
                # Switching to fallback
                logger.info("Forcing switch to fallback implementation")
                await self._switch_to_fallback()
            else:
                # Switching to API
                logger.info("Forcing switch to API implementation")

                # Get current fallback service if we're in fallback mode
                if self.use_fallback:
                    fallback_service = cast(FallbackMedicalWorkflowService, self._service)

                    # Create new API service
                    api_service = MedicalWorkflowServiceFactory.get_api_service()

                    # Check if there are pending changes
                    has_pending = await fallback_service.has_pending_changes()

                    if has_pending:
                        logger.info("Applying pending changes to API before switching")

                        # Apply pending changes for medical members
                        await self._apply_pending_changes_to_api(api_service, fallback_service, MEDICAL_DATA_FILE)

                        # Apply pending changes for events
                        await self._apply_pending_changes_to_api(api_service, fallback_service, EVENTS_DATA_FILE)

                    # Switch to API
                    self.use_fallback = False
                    self._service = api_service
                    self._api_unavailable = False
                else:
                    # Already using API, nothing to do
                    logger.info("Already using API implementation")

            logger.info(f"Forced {'fallback' if use_fallback else 'API'} implementation")

    # ===================== Sync support wrappers =====================
    def _run_async(self, coro):
        """Run coroutine safely from sync context (handles nested event loops)."""
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            # No running loop
            return asyncio.run(coro)
        else:
            # Running inside an event loop: execute in a separate thread with a new loop
            result_container: Dict[str, Any] = {}
            exc: Optional[BaseException] = None


            def runner():
                nonlocal result_container, exc
                new_loop = asyncio.new_event_loop()
                try:
                    asyncio.set_event_loop(new_loop)
                    result_container["result"] = new_loop.run_until_complete(coro)
                except BaseException as e:
                    exc = e
                finally:
                    new_loop.close()

            t = threading.Thread(target=runner, daemon=True)
            t.start()
            t.join()
            if exc:
                raise exc
            return result_container.get("result")

    # ---- Medical members ----
    def get_medical_members_sync(self, medical_id: int) -> List[AppUserDTO]:
        return cast(List[AppUserDTO], self._run_async(self.get_medical_members(medical_id)))

    def add_medical_member_sync(self, member_data: Dict, medical_id: int = 0) -> bool:
        return cast(bool, self._run_async(self.add_medical_member(member_data, medical_id)))

    def update_medical_member_sync(self, app_user_id: int, member_data: Dict) -> bool:
        return cast(bool, self._run_async(self.update_medical_member(app_user_id, member_data)))

    def delete_medical_member_sync(self, app_user_id: int, medical_id: int) -> bool:
        return cast(bool, self._run_async(self.delete_medical_member(app_user_id, medical_id)))

    # ---- Events ----
    def get_events_sync(self, event_id: Optional[int] = None,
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
                         sort: Optional[List[str]] = None) -> list[EventDTO]:
        return cast(list[EventDTO], self._run_async(self.get_events(event_id, app_user_id, medical_id, status, category,
                                                                    repeat_type, title_contains, start_date_gte,
                                                                    start_date_lte, start_date_lt, page, size, sort)))


    def get_events_with_query_params_sync(self, query_params: Dict[str, Any]) -> List[EventDTO]:
        return cast(List[EventDTO], self._run_async(self.get_events_with_query_params(query_params)))

    def add_event_sync(self, event_data: EventDTO) -> bool:
        return cast(bool, self._run_async(self.add_event(event_data)))

    def update_event_sync(self, event_id: int, event_data: EventDTO) -> bool:
        return cast(bool, self._run_async(self.update_event(event_id, event_data)))

    def delete_event_sync(self, event_id: int) -> bool:
        return cast(bool, self._run_async(self.delete_event(event_id)))

    def get_event_data_sync(self, event_id: int) -> EventDTO:
        return cast(EventDTO, self._run_async(self.get_event_data(event_id)))

    def get_user_data_sync(self, app_user_id: int) -> AppUserDTO:
        return cast(AppUserDTO, self._run_async(self.get_user_data(app_user_id)))

    async def force_sync_with_server(self) -> bool:
        """
        Force an immediate synchronization with the server.
        If using fallback implementation, this will call the fallback's force_sync_with_server method.
        If using API implementation, this will do nothing (as we're already using the API).

        Returns:
            True if the operation was successful or not needed, False otherwise
        """
        logger.info("Forcing immediate sync with server")

        if self.use_fallback:
            # If using fallback, call its force_sync_with_server method
            fallback_service = cast(FallbackMedicalWorkflowService, self._service)
            return await fallback_service.force_sync_with_server()
        else:
            # If using API, we're already synced
            logger.info("Already using API implementation, no need to sync")
            return True

    def force_sync_with_server_sync(self) -> bool:
        """
        Synchronous version of force_sync_with_server.
        """
        return cast(bool, self._run_async(self.force_sync_with_server()))




