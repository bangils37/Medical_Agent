import asyncio
import json
import logging
import os
import threading
import time
import uuid
from typing import Dict, List, Optional, Any, Tuple, Union

from backend.config.constants import get_data_dir, MEDICAL_DATA_FILE, EVENTS_DATA_FILE
from backend.services.medical_workflow.dtos import MedicalMemberDTO, EventDTO, AppUserDTO, BaseEventDTO
from backend.services.dependencies import get_api_medical_workflow_service
from backend.services.medical_workflow.abstract_medical_workflow_service import AbstractMedicalWorkflowService

logger = logging.getLogger(__name__)

class FallbackMedicalWorkflowService(AbstractMedicalWorkflowService):
    """
    Implementation of MedicalWorkflowService that uses local files for storage.
    This is used as a fallback when the external API is not available.

    Features:
    - In-memory cache to reduce file I/O operations
    - File locking to prevent concurrent access
    - Proper async/await support
    - Error handling and recovery
    - Pending updates queue for failed operations
    - Data synchronization between API and local storage
    """

    def __init__(self):
        """Initialize the Fallback Medical Service with local file paths and API Gateway"""
        self.DATA_DIR = get_data_dir()
        self.MEDICAL_DATA_FILE = MEDICAL_DATA_FILE
        self.EVENTS_DATA_FILE = EVENTS_DATA_FILE
        os.makedirs(self.DATA_DIR, exist_ok=True)

        # Initialize API Service for pulling data from server
        try:
            self.api_service = get_api_medical_workflow_service()
            logger.info("Initialized API Service for Fallback Medical Service")
        except Exception as e:
            self.api_service = None
            logger.warning(f"Failed to initialize API Service: {e}. Will operate in offline mode only.")

        # Initialize cache
        self._cache = {}
        self._cache_timestamp = {}
        self._cache_ttl = 60  # Cache TTL in seconds

        # Initialize locks for file access
        self._file_locks = {
            self.MEDICAL_DATA_FILE: threading.RLock(),
            self.EVENTS_DATA_FILE: threading.RLock()
        }

        # Queue for pending updates (for when file operations fail)
        self._pending_updates = {
            self.MEDICAL_DATA_FILE: [],
            self.EVENTS_DATA_FILE: []
        }

        # Queue for API operations to be processed in background
        self._api_operations_queue = []

        # Periodic sync configuration
        self._last_sync_time = 0  # Last time data was synced with server (Unix timestamp)
        self._sync_interval = 3600  # Sync interval in seconds (default: 1 hour)
        self._sync_task = None  # Background task for periodic sync

        # Initialize periodic sync
        self._initialize_periodic_sync()

        logger.info("Initialized Fallback Medical Service with local file storage, caching, and locking mechanisms")

    async def _load_fallback_data(self, file_path):
        """
        Tải dữ liệu từ file dự phòng với caching và locking.

        Args:
            file_path: Đường dẫn đến file dữ liệu

        Returns:
            Dữ liệu từ file hoặc từ cache
        """
        # Check cache first
        current_time = time.time()
        if file_path in self._cache and (current_time - self._cache_timestamp.get(file_path, 0)) < self._cache_ttl:
            logger.debug(f"Using cached data for {file_path}")
            return self._cache[file_path]

        # Use a lock to prevent concurrent file access
        async with asyncio.Lock():
            with self._file_locks[file_path]:
                # Check if file exists
                if os.path.exists(file_path):
                    try:
                        # Process any pending updates first
                        await self._process_pending_updates(file_path)

                        with open(file_path, "r", encoding="utf-8") as f:
                            data = json.load(f)

                            # Validate data format
                            if file_path == self.MEDICAL_DATA_FILE:
                                if isinstance(data, list):
                                    # Update cache
                                    self._cache[file_path] = data
                                    self._cache_timestamp[file_path] = current_time
                                    return data
                                else:
                                    raise TypeError("Expected data to be a list of dictionaries.")
                            else:
                                # Update cache
                                self._cache[file_path] = data
                                self._cache_timestamp[file_path] = current_time
                                return data
                    except json.JSONDecodeError as e:
                        logger.error(f"JSON decode error when reading {file_path}: {e}")
                        # Try to recover from backup if available
                        backup_path = f"{file_path}.bak"
                        if os.path.exists(backup_path):
                            logger.info(f"Attempting to recover from backup: {backup_path}")
                            try:
                                with open(backup_path, "r", encoding="utf-8") as f:
                                    data = json.load(f)
                                    # Update cache
                                    self._cache[file_path] = data
                                    self._cache_timestamp[file_path] = current_time
                                    # Save recovered data back to original file
                                    await self._save_fallback_data(file_path, data)
                                    return data
                            except Exception as backup_e:
                                logger.error(f"Failed to recover from backup: {backup_e}")
                    except Exception as e:
                        logger.error(f"Error reading fallback data from {file_path}: {e}")

                # Return default values if file doesn't exist or there was an error
                default_data = [] if file_path == self.MEDICAL_DATA_FILE else {}
                self._cache[file_path] = default_data
                self._cache_timestamp[file_path] = current_time
                return default_data

    def _convert_to_serializable(self, data):
        """
        Recursively convert Pydantic models to dictionaries for JSON serialization.

        Args:
            data: The data to convert

        Returns:
            The converted data that is JSON serializable
        """
        if hasattr(data, 'to_dict') and callable(data.to_dict):
            # Convert Pydantic model to dict using to_dict method
            return self._convert_to_serializable(data.to_dict())
        elif isinstance(data, dict):
            # Recursively convert dict values
            return {k: self._convert_to_serializable(v) for k, v in data.items()}
        elif isinstance(data, list):
            # Recursively convert list items
            return [self._convert_to_serializable(item) for item in data]
        elif isinstance(data, tuple):
            # Recursively convert tuple items
            return tuple(self._convert_to_serializable(item) for item in data)
        else:
            # Return primitive types as is
            return data

    async def _save_fallback_data(self, file_path, data):
        """
        Lưu dữ liệu vào file dự phòng với locking và backup.

        Args:
            file_path: Đường dẫn đến file dữ liệu
            data: Dữ liệu cần lưu

        Returns:
            True nếu lưu thành công, False nếu có lỗi
        """
        logger.info(f"File path {file_path}")
        async with asyncio.Lock():
            with self._file_locks[file_path]:
                try:
                    # Create directory if it doesn't exist
                    os.makedirs(os.path.dirname(file_path) or '.', exist_ok=True)

                    # Create a backup of the current file if it exists
                    if os.path.exists(file_path):
                        backup_path = f"{file_path}.bak"
                        try:
                            with open(file_path, "r", encoding="utf-8") as src:
                                with open(backup_path, "w", encoding="utf-8") as dst:
                                    dst.write(src.read())
                        except Exception as e:
                            logger.warning(f"Failed to create backup of {file_path}: {e}")

                    # Convert data to JSON serializable format
                    serializable_data = self._convert_to_serializable(data)

                    # Write the new data
                    with open(file_path, "w", encoding="utf-8") as f:
                        json.dump(serializable_data, f, indent=4, ensure_ascii=False)

                    # Update cache
                    self._cache[file_path] = data
                    self._cache_timestamp[file_path] = time.time()

                    # Clear any pending updates for this file
                    self._pending_updates[file_path] = []

                    return True
                except Exception as e:
                    logger.error(f"Error saving fallback data to {file_path}: {e}")
                    # Add to pending updates for later retry
                    self._pending_updates[file_path].append((data, time.time()))
                    return False

    async def _process_pending_updates(self, file_path):
        """
        Process any pending updates for a file.

        Args:
            file_path: The file path to process updates for
        """
        if not self._pending_updates.get(file_path):
            return

        logger.info(f"Processing {len(self._pending_updates[file_path])} pending updates for {file_path}")

        # Sort updates by timestamp
        updates = sorted(self._pending_updates[file_path], key=lambda x: x[1])

        # Apply each update
        for data, _ in updates:
            try:
                # Convert data to JSON serializable format
                serializable_data = self._convert_to_serializable(data)

                with open(file_path, "w", encoding="utf-8") as f:
                    json.dump(serializable_data, f, indent=4, ensure_ascii=False)
                logger.info(f"Successfully applied pending update to {file_path}")
            except Exception as e:
                logger.error(f"Failed to apply pending update to {file_path}: {e}")
                # Keep this update in the queue
                continue

        # Clear processed updates
        self._pending_updates[file_path] = []

    async def get_user_data(self, app_user_id: int) -> AppUserDTO:
        """Lấy dữ liệu AppUser từ local fallback theo app_user_id"""
        logger.info("Using fallback data for medical members - get_user_data")
        try:
            medical_data = list(await self._load_fallback_data(self.MEDICAL_DATA_FILE))
            for medical_member in medical_data:
                try:
                    member = medical_member.get("member", {})
                    if (member or {}).get("id", -1) == app_user_id:
                        return AppUserDTO.from_dict(member or {})
                except Exception:
                    continue
            return AppUserDTO()
        except Exception as e:
            logger.error(f"Error get_user_data from fallback: {e}")
            return AppUserDTO()

    async def get_medical_members(self, medical_id: int) -> List[AppUserDTO]:
        """Lấy danh sách thành viên gia đình từ file dự phòng, trả về List[AppUserDTO]"""
        logger.info("Using fallback data for medical members")
        try:
            medical_data = list(await self._load_fallback_data(self.MEDICAL_DATA_FILE))
            members: List[AppUserDTO] = []
            for fm in medical_data:
                try:
                    if isinstance(fm, MedicalMemberDTO):
                        fm = fm.to_dict()
                    if fm.get("medical", {}).get("id", -1) == medical_id:
                        member = fm.get("member", None)
                        if member:
                            members.append(AppUserDTO.from_dict(member or {}))
                except Exception:
                    continue
            return members
        except Exception as e:
            logger.error(f"Error getting medical members from fallback: {e}")
            return []

    async def add_medical_member(self, member_data: Union[AppUserDTO, Dict], medical_id: int) -> bool:
        """Thêm thành viên gia đình vào file dự phòng và đồng bộ với server nếu có thể. Trả về True/False"""
        logger.info("Using fallback data to add medical member")
        try:
            # Queue the API operation for background processing if API Gateway is available
            if self.api_service:
                await self._queue_api_operation(
                    adapter_name="medical",
                    operation="add_medical_member",
                    member_data=member_data,
                    medical_id=medical_id,
                )
                logger.info("Queued add_medical_member operation for background processing")

            # Always use local storage
            medical_data = list(await self._load_fallback_data(self.MEDICAL_DATA_FILE))

            # Chuẩn hóa payload member
            if isinstance(member_data, dict) and "member" in member_data:
                member_payload = dict(member_data.get("member") or {})
                relation = member_data.get("relation")
            else:
                try:
                    dto = AppUserDTO.from_dict(member_data) if isinstance(member_data, dict) else member_data
                    member_payload = dto.to_dict()
                except Exception:
                    member_payload = dict(member_data or {})
                relation = None

            # Generate a temporary ID if not provided
            if "id" not in member_payload or not member_payload["id"]:
                member_payload["id"] = time.time_ns()

            new_item: Dict[str, Any] = {
                "medical": {"id": medical_id},
                "member": member_payload,
            }
            if relation is not None:
                new_item["relation"] = relation

            medical_data.append(new_item)

            saved = await self._save_fallback_data(self.MEDICAL_DATA_FILE, medical_data)
            return bool(saved)
        except Exception as e:
            logger.error(f"Error adding medical member to fallback: {e}")
            if 'medical_data' in locals():
                self._pending_updates[self.MEDICAL_DATA_FILE].append((medical_data, time.time()))
            return False

    async def update_medical_member(self, app_user_id: int, member_data: Union[AppUserDTO, Dict], medical_id: Optional[int] = None) -> bool:
        """Cập nhật AppUser trong danh sách medical members và đồng bộ với server nếu có thể. Trả về True/False"""
        logger.info(f"Using fallback data to update medical member {app_user_id}")
        try:
            # Queue the API operation for background processing if API Gateway is available
            if self.api_service:
                await self._queue_api_operation(
                    adapter_name="medical",
                    operation="update_medical_member",
                    app_user_id=app_user_id,
                    member_data=member_data,
                    medical_id=medical_id,
                )
                logger.info("Queued update_medical_member operation for background processing")

            # Always use local storage
            medical_data = list(await self._load_fallback_data(self.MEDICAL_DATA_FILE))

            # Chuẩn hóa dữ liệu cập nhật
            try:
                update_payload = (AppUserDTO.from_dict(member_data).to_dict()
                                  if isinstance(member_data, dict) else member_data.to_dict())
            except Exception:
                update_payload = dict(member_data or {})

            updated = False
            for idx, fm in enumerate(medical_data):
                try:
                    member = fm.get("member") or {}
                    belongs_medical = True if medical_id is None else ((fm.get("medical", {}) or {}).get("id", -1) == medical_id)
                    if belongs_medical and (member.get("id", -1) == app_user_id):
                        # Merge update
                        new_member = dict(member)
                        new_member.update({k: v for k, v in update_payload.items() if v is not None})
                        fm["member"] = new_member
                        medical_data[idx] = fm
                        updated = True
                except Exception:
                    continue

            if updated:
                await self._save_fallback_data(self.MEDICAL_DATA_FILE, medical_data)
            return updated
        except Exception as e:
            logger.error(f"Error updating medical member in fallback: {e}")
            if 'medical_data' in locals():
                self._pending_updates[self.MEDICAL_DATA_FILE].append((medical_data, time.time()))
            return False

    async def delete_medical_member(self, app_user_id: int, medical_id: int) -> bool:
        """
        Xóa thành viên gia đình khỏi file dự phòng theo app_user_id và medical_id, 
        và xóa dữ liệu người dùng tương ứng. Trả về True/False
        """
        logger.info(f"Using fallback data to delete medical member {app_user_id} from family {medical_id}")
        try:
            medical_data = list(await self._load_fallback_data(self.MEDICAL_DATA_FILE))

            initial_len = len(medical_data)
            new_medical_data: List[Dict[str, Any]] = []
            for fm in medical_data:
                try:
                    med_id = (fm.get("medical", {}) or {}).get("id", -1)
                    mem_id = (fm.get("member") or {}).get("id", -1)
                    if not (med_id == medical_id and mem_id == app_user_id):
                        new_medical_data.append(fm)
                except Exception:
                    new_medical_data.append(fm)

            changed = len(new_medical_data) != initial_len
            if changed:
                # Save the updated medical_data
                await self._save_fallback_data(self.MEDICAL_DATA_FILE, new_medical_data)

                # Also delete the user data
                try:
                    await self.delete_user_data(app_user_id)
                    logger.info(f"Successfully deleted user data for app_user_id {app_user_id}")
                except Exception as e:
                    logger.error(f"Error deleting user data for app_user_id {app_user_id}: {e}")
                    # We don't raise here to ensure the medical member deletion is still considered successful

                # Queue the API operation for background processing if API Gateway is available
                if self.api_service:
                    await self._queue_api_operation(
                        adapter_name="medical",
                        operation="delete_medical_member",
                        app_user_id=app_user_id,
                        medical_id=medical_id,
                    )
                    logger.info(f"Queued delete_medical_member operation for background processing for app_user_id {app_user_id}")

            return changed
        except Exception as e:
            logger.error(f"Error deleting medical member from fallback: {e}")
            if 'medical_data' in locals():
                self._pending_updates[self.MEDICAL_DATA_FILE].append((medical_data, time.time()))
            return False

    async def get_event_data(self, event_id: Optional[int] = None) -> EventDTO:
        if event_id is None:
            return EventDTO()
        try:
            events = await self._load_fallback_data(self.EVENTS_DATA_FILE)
            str_id = str(event_id)
            item: Optional[Dict[str, Any]] = None
            if isinstance(events, dict):
                item = events.get(str_id)
                if item is None:
                    for v in events.values():
                        try:
                            if str(v.get("id", "")) == str_id:
                                item = v
                                break
                        except Exception:
                            continue
            else:
                for v in list(events or []):
                    try:
                        if str(v.get("id", "")) == str_id:
                            item = v
                            break
                    except Exception:
                        continue
            try:
                return EventDTO.from_dict(item or {})
            except Exception:
                return EventDTO()
        except Exception as e:
            logger.error(f"Error get_event_data from fallback: {e}")
            return EventDTO()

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
        """Lấy danh sách sự kiện từ file dự phòng với các bộ lọc và phân trang"""
        logger.info("Using fallback data for events")
        try:
            data = await self._load_fallback_data(self.EVENTS_DATA_FILE)
            # Chuẩn hóa dữ liệu thành list các dict sự kiện
            if isinstance(data, dict):
                items: List[Dict[str, Any]] = list(data.values())
            else:
                items = list(data or [])

            def matches(it: Dict[str, Any]) -> bool:
                try:
                    if event_id is not None and str(it.get("id", "")) != str(event_id):
                        return False
                    if app_user_id is not None and str(((it.get("appUser") or {}).get("id"))) != str(app_user_id):
                        return False
                    if medical_id is not None and str(((it.get("medical") or {}).get("id"))) != str(medical_id):
                        return False
                    if status is not None and it.get("status") != status:
                        return False
                    if category is not None and (it.get("category") or "") != category:
                        return False
                    if repeat_type is not None and (it.get("repeatType") or "") != repeat_type:
                        return False
                    if title_contains is not None and title_contains.lower() not in str(it.get("title", "")).lower():
                        return False
                    start_val = it.get("startDate") or ""
                    if start_date_gte is not None and start_val < start_date_gte:
                        return False
                    if start_date_lte is not None and start_val > start_date_lte:
                        return False
                    if start_date_lt is not None and start_val >= start_date_lt:
                        return False
                    return True
                except Exception:
                    return False

            filtered = [it for it in items if matches(it)]

            # Sắp xếp
            if sort:
                for key in reversed(sort):
                    try:
                        parts = str(key).split(",")
                        field = (parts[0] or "").strip()
                        desc = len(parts) > 1 and (parts[1] or "").strip().lower() == "desc"
                        filtered.sort(key=lambda x: x.get(field), reverse=desc)
                    except Exception:
                        continue

            # Phân trang (page 0-based)
            start_index = max(page, 0) * max(size, 1)
            end_index = start_index + max(size, 1)
            page_items = filtered[start_index:end_index]

            # Chuyển sang DTO
            result: List[EventDTO] = []
            for it in page_items:
                try:
                    result.append(EventDTO.from_dict(it or {}))
                except Exception:
                    result.append(EventDTO())
            return result
        except Exception as e:
            logger.error(f"Error getting events from fallback: {e}")
            return []


    async def get_events_with_query_params(self, query_params: Dict[str, Any]) -> List[EventDTO]:
        """
        Lấy danh sách sự kiện từ file dự phòng với các tham số truy vấn theo định dạng JHipster.

        Query params có dạng: {
            "property.operator": value,
            ...
        }

        Các operators hỗ trợ:
        - equals: Bằng
        - notEquals: Không bằng
        - greaterThan: Lớn hơn
        - lessThan: Nhỏ hơn
        - greaterThanOrEqual: Lớn hơn hoặc bằng
        - lessThanOrEqual: Nhỏ hơn hoặc bằng
        - contains: Chứa chuỗi (cho string)
        - specified: Thuộc tính được chỉ định (không null)
        - in: Thuộc tính nằm trong danh sách giá trị
        - notIn: Thuộc tính không nằm trong danh sách giá trị
        """
        logger.info("Using fallback data for events with query parameters")
        try:
            # Tải dữ liệu từ file
            data = await self._load_fallback_data(self.EVENTS_DATA_FILE)

            # Chuẩn hóa dữ liệu thành list các dict sự kiện
            if isinstance(data, dict):
                items: List[Dict[str, Any]] = list(data.values())
            else:
                items = list(data or [])

            # Xử lý pagination và sorting
            page = int(query_params.get("page", 0))
            size = int(query_params.get("size", 10))
            sort = query_params.get("sort", [])

            # Loại bỏ các tham số không phải filter
            filter_params = {k: v for k, v in query_params.items() 
                            if k not in ["page", "size", "sort"]}

            def get_nested_value(item: Dict[str, Any], property_path: str) -> Any:
                """Lấy giá trị từ nested dictionary theo đường dẫn thuộc tính"""
                parts = property_path.split(".")
                current = item

                for part in parts:
                    if part == "appUserId":
                        # Xử lý trường hợp đặc biệt cho appUserId
                        return (current.get("appUser") or {}).get("id")
                    elif part == "medicalId":
                        # Xử lý trường hợp đặc biệt cho medicalId
                        return (current.get("medical") or {}).get("id")
                    elif isinstance(current, dict) and part in current:
                        current = current[part]
                    else:
                        return None

                return current

            def matches_filter(item: Dict[str, Any], filter_key: str, filter_value: Any) -> bool:
                """Kiểm tra xem item có khớp với bộ lọc không"""
                try:
                    # Tách thuộc tính và toán tử
                    parts = filter_key.split(".")
                    if len(parts) < 2:
                        return True  # Bỏ qua nếu không đúng định dạng

                    # Toán tử là phần cuối cùng
                    operator = parts[-1]
                    # Thuộc tính là tất cả các phần trước toán tử
                    property_path = ".".join(parts[:-1])

                    # Lấy giá trị của thuộc tính
                    item_value = get_nested_value(item, property_path)

                    # So sánh theo toán tử
                    if operator == "equals":
                        return str(item_value) == str(filter_value)
                    elif operator == "notEquals":
                        return str(item_value) != str(filter_value)
                    elif operator == "greaterThan":
                        return item_value > filter_value
                    elif operator == "lessThan":
                        return item_value < filter_value
                    elif operator == "greaterThanOrEqual":
                        return item_value >= filter_value
                    elif operator == "lessThanOrEqual":
                        return item_value <= filter_value
                    elif operator == "contains":
                        return filter_value.lower() in str(item_value).lower() if item_value else False
                    elif operator == "specified":
                        return item_value is not None if filter_value else item_value is None
                    elif operator == "in":
                        if isinstance(filter_value, list):
                            return str(item_value) in [str(v) for v in filter_value]
                        return str(item_value) == str(filter_value)
                    elif operator == "notIn":
                        if isinstance(filter_value, list):
                            return str(item_value) not in [str(v) for v in filter_value]
                        return str(item_value) != str(filter_value)
                    else:
                        # Toán tử không được hỗ trợ
                        return True
                except Exception as e:
                    logger.warning(f"Error applying filter {filter_key}: {e}")
                    return False

            # Lọc các items theo tất cả các bộ lọc
            filtered_items = items
            for filter_key, filter_value in filter_params.items():
                filtered_items = [item for item in filtered_items 
                                if matches_filter(item, filter_key, filter_value)]

            # Sắp xếp
            if sort:
                for key in reversed(sort):
                    try:
                        parts = str(key).split(",")
                        field = (parts[0] or "").strip()
                        desc = len(parts) > 1 and (parts[1] or "").strip().lower() == "desc"
                        filtered_items.sort(key=lambda x: x.get(field), reverse=desc)
                    except Exception:
                        continue

            # Phân trang (page 0-based)
            start_index = max(page, 0) * max(size, 1)
            end_index = start_index + max(size, 1)
            page_items = filtered_items[start_index:end_index]

            # Chuyển sang DTO
            result: List[EventDTO] = []
            for it in page_items:
                try:
                    result.append(EventDTO.from_dict(it or {}))
                except Exception:
                    result.append(EventDTO())

            return result
        except Exception as e:
            logger.error(f"Error getting events with query params from fallback: {e}")
            return []


    async def add_event(self, event_data: EventDTO) -> bool:
        """Thêm sự kiện mới vào file dự phòng và đồng bộ với server nếu có thể. Trả về True/False"""
        logger.info("Using fallback data to add event")
        try:
            # Queue the API operation for background processing if API Gateway is available
            if self.api_service:
                await self._queue_api_operation(
                    adapter_name="event",
                    operation="add_event",
                    event_data=event_data,
                )
                logger.info("Queued add_event operation for background processing")

            # Always use local storage
            events_data = await self._load_fallback_data(self.EVENTS_DATA_FILE)
            if not isinstance(events_data, dict):
                # Chuẩn hóa về dict
                events_list = list(events_data or [])
                events_data = {}
                for it in events_list:
                    try:
                        k = str(it.get("id", uuid.uuid4()))
                    except Exception:
                        k = str(uuid.uuid4())
                    events_data[k] = it

            # Chuẩn hóa payload từ DTO/dict
            try:
                payload = (event_data.to_dict() if isinstance(event_data, EventDTO) else EventDTO.from_dict(event_data).to_dict())
            except Exception:
                payload = {}

            # Tạo ID nếu chưa có
            event_id = str(payload.get("id") or "")
            if not event_id:
                # Tạo ID số tiếp theo nếu có thể, nếu không dùng UUID
                try:
                    numeric_ids = [int(k) for k in events_data.keys() if str(k).isdigit()]
                    if numeric_ids:
                        event_id = str(max(numeric_ids) + 1)
                    else:
                        event_id = str(uuid.uuid4())
                except Exception:
                    event_id = str(uuid.uuid4())
                payload["id"] = event_id

            events_data[str(event_id)] = payload
            saved = await self._save_fallback_data(self.EVENTS_DATA_FILE, events_data)
            return bool(saved)
        except Exception as e:
            logger.error(f"Error adding event to fallback: {e}")
            if 'events_data' in locals():
                self._pending_updates[self.EVENTS_DATA_FILE].append((events_data, time.time()))
            return False

    async def update_event(self, event_id: int, event_data: EventDTO) -> bool:
        """Cập nhật sự kiện trong file dự phòng và đồng bộ với server nếu có thể. Trả về True/False"""
        logger.info(f"Using fallback data to update event {event_id}")
        try:
            # Queue the API operation for background processing if API Gateway is available
            if self.api_service:
                await self._queue_api_operation(
                    adapter_name="event",
                    operation="update_event",
                    event_id=event_id,
                    event_data=event_data,
                )
                logger.info("Queued update_event operation for background processing")

            # Always use local storage
            events_data = await self._load_fallback_data(self.EVENTS_DATA_FILE)
            if not isinstance(events_data, dict):
                events_list = list(events_data or [])
                events_data = {}
                for it in events_list:
                    try:
                        k = str(it.get("id", uuid.uuid4()))
                    except Exception:
                        k = str(uuid.uuid4())
                    events_data[k] = it

            try:
                payload = (event_data.to_dict() if isinstance(event_data, EventDTO) else EventDTO.from_dict(event_data).to_dict())
            except Exception:
                payload = {}

            str_id = str(event_id)
            if str_id in events_data:
                # Merge update
                cur = dict(events_data[str_id] or {})
                for k, v in list(payload.items()):
                    if v is None:
                        continue
                    cur[k] = v
                cur["id"] = str_id
                events_data[str_id] = cur
                await self._save_fallback_data(self.EVENTS_DATA_FILE, events_data)
                return True
            else:
                logger.warning(f"Event with ID {event_id} not found in fallback data")
                return False
        except Exception as e:
            logger.error(f"Error updating event in fallback: {e}")
            if 'events_data' in locals():
                self._pending_updates[self.EVENTS_DATA_FILE].append((events_data, time.time()))
            return False

    async def delete_event(self, event_id: int) -> bool:
        """Xóa sự kiện khỏi file dự phòng theo event_id và đồng bộ với server nếu có thể. Trả về True/False"""
        logger.info(f"Using fallback data to delete event {event_id}")
        try:
            # Queue the API operation for background processing if API Gateway is available
            if self.api_service:
                await self._queue_api_operation(
                    adapter_name="event",
                    operation="delete_event",
                    event_id=event_id,
                )
                logger.info("Queued delete_event operation for background processing")

            # Always use local storage
            events_data = await self._load_fallback_data(self.EVENTS_DATA_FILE)

            removed = False
            if isinstance(events_data, dict):
                str_id = str(event_id)
                if str_id in events_data:
                    del events_data[str_id]
                    removed = True
                else:
                    # Thử tìm theo giá trị id trong value
                    to_delete = None
                    for k, v in list(events_data.items()):
                        try:
                            if str(v.get("id", "")) == str_id:
                                to_delete = k
                                break
                        except Exception:
                            continue
                    if to_delete is not None:
                        del events_data[to_delete]
                        removed = True
            else:
                # Dạng list
                new_list: List[Dict[str, Any]] = []
                str_id = str(event_id)
                for it in list(events_data or []):
                    try:
                        if str(it.get("id", "")) == str_id:
                            removed = True
                            continue
                    except Exception:
                        pass
                    new_list.append(it)
                events_data = {str(i.get("id", uuid.uuid4())): i for i in new_list}

            if removed:
                await self._save_fallback_data(self.EVENTS_DATA_FILE, events_data)
            return removed
        except Exception as e:
            logger.error(f"Error deleting event from fallback: {e}")
            if 'events_data' in locals():
                self._pending_updates[self.EVENTS_DATA_FILE].append((events_data, time.time()))
            return False

    async def get_all_medical_members(self) -> List[MedicalMemberDTO]:
        """Trả về toàn bộ các MedicalMemberDTO từ dữ liệu fallback"""
        logger.info("Using fallback data for get_all_medical_members")
        try:
            data = await self._load_fallback_data(self.MEDICAL_DATA_FILE)
            items = list(data or [])
            result: List[MedicalMemberDTO] = []
            for it in items:
                try:
                    result.append(MedicalMemberDTO.from_dict(it or {}))
                except Exception:
                    result.append(MedicalMemberDTO())
            return result
        except Exception as e:
            logger.error(f"Error get_all_medical_members from fallback: {e}")
            return []

    async def get_event_app_data(self, event_id: Optional[int] = None) -> BaseEventDTO:
        """Lấy dữ liệu sự kiện (dạng rút gọn) từ fallback"""
        if event_id is None:
            return BaseEventDTO()
        try:
            events = await self._load_fallback_data(self.EVENTS_DATA_FILE)
            str_id = str(event_id)
            item: Optional[Dict[str, Any]] = None
            if isinstance(events, dict):
                item = events.get(str_id)
                if item is None:
                    for v in events.values():
                        try:
                            if str(v.get("id", "")) == str_id:
                                item = v
                                break
                        except Exception:
                            continue
            else:
                for v in list(events or []):
                    try:
                        if str(v.get("id", "")) == str_id:
                            item = v
                            break
                    except Exception:
                        continue
            try:
                return BaseEventDTO.from_dict(item or {})
            except Exception:
                return BaseEventDTO()
        except Exception as e:
            logger.error(f"Error get_event_app_data from fallback: {e}")
            return BaseEventDTO()

    async def delete_user_data(self, app_user_id: int) -> bool:
        """Xóa tất cả dấu vết AppUser khỏi dữ liệu fallback (medical members + events)"""
        logger.info(f"Using fallback data to delete user {app_user_id}")
        changed_any = False
        try:
            # Xóa trong medical members (list)
            medical_data = list(await self._load_fallback_data(self.MEDICAL_DATA_FILE))
            initial_len = len(medical_data)
            new_medical_list: List[Dict[str, Any]] = []
            for fm in medical_data:
                try:
                    if (fm.get("member") or {}).get("id", -1) == app_user_id:
                        continue
                except Exception:
                    pass
                new_medical_list.append(fm)
            if len(new_medical_list) != initial_len:
                await self._save_fallback_data(self.MEDICAL_DATA_FILE, new_medical_list)
                changed_any = True
        except Exception as e:
            logger.error(f"Error deleting user from family fallback: {e}")

        try:
            # Xóa trong events (dict hoặc list), chuẩn hóa về dict
            events_data = await self._load_fallback_data(self.EVENTS_DATA_FILE)
            if isinstance(events_data, dict):
                to_delete = []
                for k, v in list(events_data.items()):
                    try:
                        if str((v.get("appUser") or {}).get("id", "")) == str(app_user_id):
                            to_delete.append(k)
                    except Exception:
                        continue
                for k in to_delete:
                    del events_data[k]
                if to_delete:
                    await self._save_fallback_data(self.EVENTS_DATA_FILE, events_data)
                    changed_any = True
            else:
                new_list: List[Dict[str, Any]] = []
                for v in list(events_data or []):
                    try:
                        if str((v.get("appUser") or {}).get("id", "")) == str(app_user_id):
                            continue
                    except Exception:
                        pass
                    new_list.append(v)
                new_dict = {str(i.get("id", uuid.uuid4())): i for i in new_list}
                if len(new_dict) != len(list(events_data or [])):
                    await self._save_fallback_data(self.EVENTS_DATA_FILE, new_dict)
                    changed_any = True
        except Exception as e:
            logger.error(f"Error deleting user from events fallback: {e}")
        return changed_any

    # Data synchronization methods

    async def should_sync_with_server(self) -> bool:
        """
        Check if it's time to sync with the server based on the elapsed time since the last sync.

        Returns:
            True if sync is needed, False otherwise
        """
        current_time = time.time()
        time_since_last_sync = current_time - self._last_sync_time

        # Sync is needed if we've never synced or if the sync interval has elapsed
        return self._last_sync_time == 0 or time_since_last_sync >= self._sync_interval

    async def force_sync_with_server(self) -> bool:
        """
        Force an immediate synchronization with the server.
        This is a public method that can be called when immediate sync is required.

        Returns:
            True if the operation was successful, False otherwise
        """
        logger.info("Forcing immediate sync with server")
        return await self.pull_data_from_server(force=True)

    async def pull_data_from_server(self, force: bool = False) -> bool:
        """
        Pull data from the server to update local information.
        This method fetches data from the API and updates the local files.

        Args:
            force: If True, sync regardless of the time elapsed since the last sync

        Returns:
            True if the operation was successful, False otherwise
        """
        if not self.api_service:
            logger.warning("Cannot pull data from server: API Gateway not initialized")
            return False

        # Check if sync is needed based on the time elapsed
        if not force and not await self.should_sync_with_server():
            logger.info("Skipping server sync: not enough time elapsed since last sync")
            return True

        success = True
        try:
            # Pull medical members data
            logger.info("Pulling medical members data from server")
            try:
                medical_members = await self.api_service.get_all_medical_members()
                if medical_members:
                    await self.sync_from_api(self.MEDICAL_DATA_FILE, medical_members)
                    logger.info(f"Successfully pulled {len(medical_members)} medical members from server")
                else:
                    logger.warning("No medical members data received from server")
                    success = False
            except Exception as e:
                logger.error(f"Error pulling medical members data from server: {e}")
                success = False

            # Pull events data
            logger.info("Pulling events data from server")
            try:
                # Get all events (this might need pagination for large datasets)
                events = await self.api_service.get_events(size=1000)
                if events:
                    # Convert list to dict with event_id as key
                    events_dict = {str(event.id): event.to_dict() if hasattr(event, 'to_dict') else event 
                                  for event in events if hasattr(event, 'id') and event.id}
                    await self.sync_from_api(self.EVENTS_DATA_FILE, events_dict)
                    logger.info(f"Successfully pulled {len(events_dict)} events from server")
                else:
                    logger.warning("No events data received from server")
                    success = False
            except Exception as e:
                logger.error(f"Error pulling events data from server: {e}")
                success = False

            # Update the last sync time if the sync was successful
            if success:
                self._last_sync_time = time.time()
                logger.info(f"Updated last sync time to {self._last_sync_time}")

            return success
        except Exception as e:
            logger.error(f"Error in pull_data_from_server: {e}")
            return False

    async def sync_from_api(self, file_path: str, api_data: Any) -> bool:
        """
        Synchronize local fallback data with data from the API.
        This is called when the API is available and we want to ensure
        our local data is up-to-date.

        Args:
            file_path: The file path to synchronize
            api_data: The data from the API

        Returns:
            True if synchronization was successful, False otherwise
        """
        logger.info(f"Synchronizing local data with API data for {file_path}")
        try:
            # Load current local data
            local_data = await self._load_fallback_data(file_path)

            # For medical members (list-based data)
            if file_path == self.MEDICAL_DATA_FILE:
                # Create a map of API data by ID for easier comparison
                api_data_map = {str(item.get("id", "")): item for item in api_data if "id" in item}

                # Create a map of local data by ID
                local_data_map = {str(item.get("id", "")): item for item in local_data if "id" in item}

                # Merge data, preferring API data but keeping local-only items
                merged_data = []

                # Add all API items
                merged_data.extend(api_data)

                # Add local-only items (items in local_data but not in api_data)
                for local_id, local_item in local_data_map.items():
                    if local_id not in api_data_map:
                        merged_data.append(local_item)

                # Save merged data
                await self._save_fallback_data(file_path, merged_data)

            # For events (dict-based data)
            else:
                # Merge data, preferring API data but keeping local-only items
                merged_data = {}

                # Add all API items
                merged_data.update(api_data)

                # Add local-only items (items in local_data but not in api_data)
                for local_id, local_item in local_data.items():
                    if local_id not in api_data:
                        merged_data[local_id] = local_item

                # Save merged data
                await self._save_fallback_data(file_path, merged_data)

            logger.info(f"Successfully synchronized local data with API data for {file_path}")
            return True

        except Exception as e:
            logger.error(f"Error synchronizing local data with API data for {file_path}: {e}")
            return False

    async def get_pending_changes(self, file_path: str) -> Tuple[List[Dict], List[str]]:
        """
        Get pending changes that need to be applied to the API.
        This includes new items and updated items.

        Args:
            file_path: The file path to get pending changes for

        Returns:
            A tuple of (new_or_updated_items, deleted_item_ids)
        """
        logger.info(f"Getting pending changes for {file_path}")
        try:
            # Check if we have any pending updates
            if not self._pending_updates.get(file_path):
                logger.info(f"No pending updates for {file_path}")
                return [], []

            # Get the latest pending update
            latest_data, _ = sorted(self._pending_updates[file_path], key=lambda x: x[1])[-1]

            # For medical members (list-based data)
            if file_path == self.MEDICAL_DATA_FILE:
                # We don't track deletions for medical members yet, so just return all items
                return latest_data, []

            # For events (dict-based data)
            else:
                # Load the original data (if available)
                original_data = {}
                backup_path = f"{file_path}.bak"
                if os.path.exists(backup_path):
                    try:
                        with open(backup_path, "r", encoding="utf-8") as f:
                            original_data = json.load(f)
                    except Exception as e:
                        logger.error(f"Error loading original data from backup: {e}")

                # Identify new or updated items
                new_or_updated = []
                for item_id, item in latest_data.items():
                    if item_id not in original_data or item != original_data[item_id]:
                        new_or_updated.append(item)

                # Identify deleted items
                deleted_ids = []
                for item_id in original_data:
                    if item_id not in latest_data:
                        deleted_ids.append(item_id)

                logger.info(f"Found {len(new_or_updated)} new/updated items and {len(deleted_ids)} deleted items for {file_path}")
                return new_or_updated, deleted_ids

        except Exception as e:
            logger.error(f"Error getting pending changes for {file_path}: {e}")
            return [], []

    async def mark_changes_synced(self, file_path: str) -> None:
        """
        Mark all pending changes as synchronized.
        This is called after successfully applying changes to the API.

        Args:
            file_path: The file path to mark changes as synced for
        """
        logger.info(f"Marking changes as synced for {file_path}")
        try:
            # Clear pending updates for this file
            self._pending_updates[file_path] = []

            # Create a new backup of the current state
            current_data = await self._load_fallback_data(file_path)
            backup_path = f"{file_path}.bak"

            try:
                # Convert data to JSON serializable format
                serializable_data = self._convert_to_serializable(current_data)

                with open(backup_path, "w", encoding="utf-8") as f:
                    json.dump(serializable_data, f, indent=4, ensure_ascii=False)
                logger.info(f"Created new backup of synced state for {file_path}")
            except Exception as e:
                logger.warning(f"Failed to create backup of synced state for {file_path}: {e}")

        except Exception as e:
            logger.error(f"Error marking changes as synced for {file_path}: {e}")

    async def has_pending_changes(self) -> bool:
        """
        Check if there are any pending changes that need to be applied to the API.

        Returns:
            True if there are pending changes, False otherwise
        """
        return any(self._pending_updates.values())

    async def _queue_api_operation(self, adapter_name: str, operation: str, **kwargs) -> None:
        """
        Add an API operation to the queue for background processing.

        Args:
            adapter_name: The name of the API adapter to use
            operation: The operation to perform
            **kwargs: The arguments to pass to the operation
        """
        logger.info(f"Queuing API operation: {adapter_name}.{operation}")
        self._api_operations_queue.append({
            'adapter_name': adapter_name,
            'operation': operation,
            'kwargs': kwargs,
            'timestamp': time.time()
        })

    async def _process_api_operations_queue(self) -> None:
        """
        Process the API operations queue in the background.
        This method is called periodically by the background task.
        """
        if not self.api_service:
            logger.warning("Cannot process API operations queue: API Gateway not initialized")
            return

        if not self._api_operations_queue:
            return

        logger.info(f"Processing {len(self._api_operations_queue)} API operations in queue")

        # Process operations in order (FIFO)
        operations_to_process = self._api_operations_queue.copy()
        self._api_operations_queue = []

        for operation in operations_to_process:
            try:
                adapter_name = operation['adapter_name']
                op_name = operation['operation']
                kwargs = operation['kwargs']

                logger.info(f"Executing API operation: {adapter_name}.{op_name}")

                # Call the API
                result = await getattr(self.api_service, op_name)(**kwargs)

                if result:
                    logger.info(f"Successfully executed API operation: {adapter_name}.{op_name}")
                else:
                    logger.warning(f"API operation returned False: {adapter_name}.{op_name}")
                    # Re-queue the operation for later retry
                    await self._queue_api_operation(adapter_name, op_name, **kwargs)
            except Exception as e:
                logger.error(f"Error processing API operation: {e}")
                # Re-queue the operation for later retry
                await self._queue_api_operation(
                    operation['adapter_name'], 
                    operation['operation'], 
                    **operation['kwargs']
                )

    def _initialize_periodic_sync(self):
        """
        Periodic sync disabled (medical removal).
        """
        return

    def __del__(self):
        """
        Cleanup when the service is destroyed.
        Cancel any running background tasks.
        """
        if self._sync_task and not self._sync_task.cancelled():
            try:
                self._sync_task.cancel()
                logger.info("Cancelled periodic sync task")
            except Exception as e:
                logger.error(f"Error cancelling periodic sync task: {e}")




