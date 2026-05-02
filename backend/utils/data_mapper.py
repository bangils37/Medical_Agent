import datetime
import json
import os
import shutil
from typing import Dict, Optional

from backend.utils.logging import get_logger
from backend.utils.timezone_utils import get_hanoi_now, get_hanoi_datetime_iso, get_hanoi_timestamp

# Tạo logger cho module DataMapper
logger = get_logger(__name__)


class DataMapper:
    """Lớp chuyển đổi giữa cấu trúc dữ liệu nội bộ và API"""

    @staticmethod
    def map_local_member_to_api(member_data: Dict, medical_id: int = 0) -> Dict:
        """Chuyển đổi dữ liệu thành viên từ định dạng nội bộ sang định dạng API"""
        # Chuyển đổi từ định dạng nội bộ:
        # {
        #   "name": "Tên thành viên",
        #   "age": "30",
        #   "preferences": {...}
        # }
        # Sang MedicalMemberDTO theo định dạng API:
        # {
        #   "id": app user id
        #   "relation": "string",
        #   "medical": {...},
        #   "member": {
        #     "id": {
        #     "fullName": "string",
        #     "phoneNumber": "string",
        #     "dob": "2025-04-16T02:48:29.425Z",
        #     "address": "string",
        #     "description": "string",
        #     ...
        #     }
        # }

        # Tạo mô tả từ preferences nếu có
        description = ""
        if member_data.get("preferences"):
            prefs = []
            for key, value in member_data.get("preferences", {}).items():
                prefs.append(f"{key}: {value}")
            description = "Sở thích: " + ", ".join(prefs)

        # Ước tính năm sinh từ tuổi (nếu có)
        dob = get_hanoi_datetime_iso()
        if member_data.get("age") and member_data["age"].isdigit():
            birth_year = get_hanoi_now().year - int(member_data["age"])
            dob = datetime.datetime(birth_year, 1, 1).isoformat()
        id = int(get_hanoi_timestamp() * 1000)
        return {
            "id": id,
            "relation": "medical",  # Giá trị mặc định cho relation
            "medical": {
                "id": medical_id,
                "name": "Medical-Workflow-Service",
                "owner": {
                    "id": 0,
                    "fullName": "Owner",
                    # "phoneNumber": "",
                    "dob": get_hanoi_datetime_iso(),
                    "address": "",
                    "description": "",
                    "user": {
                        "id": 0,
                        "login": ""
                    }
                }
            },
            "member": {
                "id": id,
                "fullName": member_data.get("name", ""),
                # "phoneNumber": "",
                "dob": dob,
                "address": "",
                "description": description,
                "user": {
                    "id": 0,
                    "login": ""
                }
            }
        }


    @staticmethod
    def map_local_event_to_api(event_data: Dict, user_id: int = 1, medical_id: Optional[int] = None,
                               is_update: bool = False) -> Dict:
        """
        Chuyển đổi dữ liệu sự kiện từ định dạng nội bộ sang định dạng API

        FIXED: Đảm bảo startDate và cronExpression consistent với nhau
        - Ưu tiên calculated time từ cron expression cho ONCE events (CREATE mode)
        - Ưu tiên new time và generate new cron cho UPDATE mode
        - Xử lý các trường hợp edge cases
        - Comprehensive logging cho debugging

        Args:
            event_data: Dữ liệu sự kiện nội bộ
            user_id: ID người dùng (mặc định là 1 nếu không được cung cấp)
            medical_id: ID y tế (tùy chọn)
            is_update: Flag để phân biệt update vs create operation

        Returns:
            Dict: Dữ liệu sự kiện theo format API
        """
        # ===== STEP 1: INPUT VALIDATION & LOGGING =====
        logger.info(f"🔍 === DATA_MAPPER INPUT ANALYSIS ===")
        logger.info(f"    Is Update Operation: {is_update}")
        logger.info(f"    Event data keys: {list(event_data.keys())}")
        logger.info(f"    Original date: '{event_data.get('date')}'")
        logger.info(f"    Original time: '{event_data.get('time')}'")
        logger.info(f"    Repeat type: '{event_data.get('repeat_type', 'ONCE')}'")
        logger.info(f"    Cron expression: '{event_data.get('cron_expression', '')}'")
        logger.info(f"    User ID: {user_id}")
        logger.info(f"    Medical ID: {medical_id}")

        # ===== STEP 2: EXTRACT AND VALIDATE INPUT DATA =====
        original_date = event_data.get("date", "")
        original_time = event_data.get("time", "08:00")
        cron_expression = event_data.get("cron_expression", "")
        repeat_type = event_data.get("repeat_type", "ONCE")

        # Initialize time variables
        calculated_time_from_cron = None
        final_time_to_use = original_time
        final_date_to_use = original_date

        # ===== STEP 3: TIME PROCESSING LOGIC - DIFFERENT FOR UPDATE vs CREATE =====

        if is_update:
            # ===== UPDATE MODE: Ưu tiên time mới, tạo cron mới =====
            logger.info(f"🔄 UPDATE MODE: Prioritizing new time over old cron")

            if original_time and original_time != "08:00":
                # User cung cấp time mới -> sử dụng time mới
                final_time_to_use = original_time
                logger.info(f"✅ Using new time for update: {final_time_to_use}")

                # ===== GENERATE NEW CRON for updated time =====
                if original_date and repeat_type == "ONCE":
                    try:
                        # Parse date và time để tạo cron mới
                        date_parts = original_date.split("-")
                        time_parts = final_time_to_use.split(":")

                        if len(date_parts) == 3 and len(time_parts) == 2:
                            year, month, day = map(int, date_parts)
                            hour, minute = map(int, time_parts[:2])

                            # Validate ranges
                            if (1 <= month <= 12 and 1 <= day <= 31 and
                                    0 <= hour <= 23 and 0 <= minute <= 59 and
                                    2020 <= year <= 2030):

                                # Tạo cron expression mới với time mới
                                new_cron = f"0 {minute} {hour} {day} {month} ? {year}"
                                cron_expression = new_cron

                                logger.info(f"🆕 Generated NEW cron for update: {new_cron}")
                                logger.info(f"    Based on: date={original_date}, time={final_time_to_use}")
                            else:
                                logger.warning(f"⚠️ Invalid date/time values for cron generation")
                        else:
                            logger.warning(f"⚠️ Invalid date/time format for cron generation")

                    except Exception as e:
                        logger.error(f"❌ Error generating new cron: {e}")
                        # Fallback: sử dụng time từ input, cron sẽ không consistent nhưng vẫn hoạt động

            elif cron_expression and cron_expression.strip():
                # Không có time mới nhưng có cron cũ -> extract time từ cron cũ
                logger.info(f"ℹ️ No new time provided, extracting from existing cron")
                try:
                    cron_parts = cron_expression.strip().split()
                    if len(cron_parts) >= 3:
                        minute = cron_parts[1]
                        hour = cron_parts[2]

                        if minute.isdigit() and hour.isdigit():
                            hour_int = int(hour)
                            minute_int = int(minute)

                            if 0 <= hour_int <= 23 and 0 <= minute_int <= 59:
                                final_time_to_use = f"{hour_int:02d}:{minute_int:02d}"
                                logger.info(f"✅ Extracted time from existing cron: {final_time_to_use}")
                except Exception as e:
                    logger.error(f"❌ Error extracting time from existing cron: {e}")
            else:
                # Không có time mới và không có cron -> giữ default
                logger.info(f"ℹ️ No time info provided, using default: {final_time_to_use}")

        else:
            # ===== CREATE MODE: Logic cũ (extract từ cron nếu có) =====
            logger.info(f"🆕 CREATE MODE: Using existing logic for cron extraction")

            if cron_expression and cron_expression.strip() and repeat_type == "ONCE":
                logger.info(f"🔧 Attempting to extract time from cron for ONCE event...")

                try:
                    # Parse Quartz cron format: "second minute hour day-of-month month day-of-week year"
                    cron_parts = cron_expression.strip().split()

                    if len(cron_parts) >= 6:
                        second = cron_parts[0]
                        minute = cron_parts[1]
                        hour = cron_parts[2]
                        day_of_month = cron_parts[3]
                        month = cron_parts[4]
                        day_of_week = cron_parts[5]
                        year = cron_parts[6] if len(cron_parts) > 6 else None

                        logger.info(f"    Cron parts: second={second}, minute={minute}, hour={hour}")
                        logger.info(f"    Date parts: day={day_of_month}, month={month}, year={year}")

                        # Validate and extract time components
                        if minute.isdigit() and hour.isdigit():
                            hour_int = int(hour)
                            minute_int = int(minute)

                            # Validate ranges
                            if 0 <= hour_int <= 23 and 0 <= minute_int <= 59:
                                calculated_time_from_cron = f"{hour_int:02d}:{minute_int:02d}"
                                logger.info(f"    ✅ Extracted valid time from cron: {calculated_time_from_cron}")

                                # Extract date từ cron nếu có
                                if (day_of_month.isdigit() and month.isdigit() and
                                        year and year.isdigit()):

                                    day_int = int(day_of_month)
                                    month_int = int(month)
                                    year_int = int(year)

                                    # Validate date ranges
                                    if (1 <= day_int <= 31 and 1 <= month_int <= 12 and
                                            2020 <= year_int <= 2030):

                                        calculated_date_from_cron = f"{year_int}-{month_int:02d}-{day_int:02d}"
                                        logger.info(
                                            f"    ✅ Extracted valid date from cron: {calculated_date_from_cron}")

                                        # Override date if cron date is different from original
                                        if calculated_date_from_cron != original_date:
                                            logger.info(
                                                f"    🔄 Overriding date: {original_date} → {calculated_date_from_cron}")
                                            final_date_to_use = calculated_date_from_cron
                            else:
                                logger.warning(
                                    f"    ⚠️ Invalid time range in cron: hour={hour_int}, minute={minute_int}")
                        else:
                            logger.warning(
                                f"    ⚠️ Non-numeric time components in cron: hour='{hour}', minute='{minute}'")
                    else:
                        logger.warning(f"    ⚠️ Invalid cron format - expected 6+ parts, got {len(cron_parts)}")

                except (ValueError, IndexError) as e:
                    logger.error(f"    ❌ Error parsing cron expression '{cron_expression}': {e}")
                except Exception as e:
                    logger.error(f"    ❌ Unexpected error parsing cron: {e}", exc_info=True)

        # ===== STEP 4: DETERMINE FINAL TIME TO USE =====
        if is_update:
            # Update mode: ưu tiên time mới
            if original_time and original_time != "08:00":
                final_time_to_use = original_time
                logger.info(f"🎯 UPDATE DECISION: Using new time: {final_time_to_use}")
            elif calculated_time_from_cron:
                final_time_to_use = calculated_time_from_cron
                logger.info(f"🎯 UPDATE DECISION: Using time from existing cron: {final_time_to_use}")
            else:
                final_time_to_use = "08:00"
                logger.info(f"🎯 UPDATE DECISION: Using default time: {final_time_to_use}")
        else:
            # Create mode: logic cũ
            if calculated_time_from_cron:
                final_time_to_use = calculated_time_from_cron
                logger.info(f"🎯 CREATE DECISION: Using calculated time from cron: {final_time_to_use}")
            elif original_time and original_time != "08:00":
                final_time_to_use = original_time
                logger.info(f"🎯 CREATE DECISION: Using original explicit time: {final_time_to_use}")
            else:
                final_time_to_use = "08:00"
                logger.info(f"🎯 CREATE DECISION: Using default time: {final_time_to_use}")

        # ===== STEP 5: CREATE CONSISTENT startDate =====
        start_date = None

        if final_date_to_use and final_time_to_use:
            try:
                logger.info(f"🔧 Creating startDate from: date='{final_date_to_use}', time='{final_time_to_use}'")

                # Parse date components
                date_parts = final_date_to_use.split("-")
                if len(date_parts) != 3:
                    raise ValueError(f"Invalid date format: {final_date_to_use}")

                # Parse time components
                time_parts = final_time_to_use.split(":")
                if len(time_parts) != 2:
                    raise ValueError(f"Invalid time format: {final_time_to_use}")

                # Convert to integers
                year, month, day = map(int, date_parts)
                hour, minute = map(int, time_parts[:2])

                # Validate ranges
                if not (1 <= month <= 12):
                    raise ValueError(f"Invalid month: {month}")
                if not (1 <= day <= 31):
                    raise ValueError(f"Invalid day: {day}")
                if not (0 <= hour <= 23):
                    raise ValueError(f"Invalid hour: {hour}")
                if not (0 <= minute <= 59):
                    raise ValueError(f"Invalid minute: {minute}")

                # Create datetime object (local time Vietnam)
                local_datetime = datetime.datetime(year, month, day, hour, minute)

                # Convert to ISO format with Z suffix (treating as UTC for API compatibility)
                start_date = local_datetime.isoformat() + 'Z'

                logger.info(f"✅ Created consistent startDate: {start_date}")
                logger.info(f"    Breakdown: {year}-{month:02d}-{day:02d}T{hour:02d}:{minute:02d}:00Z")

            except (ValueError, IndexError) as e:
                logger.error(f"❌ Error parsing date/time '{final_date_to_use}' '{final_time_to_use}': {e}")
                # Fallback to current time
                start_date = get_hanoi_datetime_iso() + 'Z'
                logger.warning(f"⚠️ Using fallback startDate: {start_date}")

            except Exception as e:
                logger.error(f"❌ Unexpected error creating startDate: {e}", exc_info=True)
                start_date = get_hanoi_datetime_iso() + 'Z'
                logger.warning(f"⚠️ Using fallback startDate: {start_date}")
        else:
            # No valid date/time provided
            start_date = get_hanoi_datetime_iso() + 'Z'
            logger.warning(f"⚠️ Missing date/time, using current time as startDate: {start_date}")

        # ===== STEP 6: PROCESS DESCRIPTION AND PARTICIPANTS =====
        description = event_data.get("description", "") or ""
        participants = event_data.get("participants", [])

        if participants and isinstance(participants, list):
            if description:
                description += "\n\nNgười tham gia: " + ", ".join(participants)
            else:
                description = "Người tham gia: " + ", ".join(participants)
            logger.info(f"📝 Added {len(participants)} participants to description")

        # ===== STEP 7: PROCESS EVENT METADATA =====

        # Event ID handling
        event_id = 0
        if "id" in event_data and event_data["id"]:
            try:
                event_id = int(event_data["id"])
                logger.info(f"🆔 Using existing event ID: {event_id}")
            except (ValueError, TypeError):
                logger.warning(f"⚠️ Invalid event ID '{event_data['id']}', using 0 for new event")

        # Repeat type validation
        valid_repeat_types = ["ONCE", "RECURRING"]
        if repeat_type not in valid_repeat_types:
            logger.warning(f"⚠️ Invalid repeat type '{repeat_type}', defaulting to 'ONCE'")
            repeat_type = "ONCE"

        # Status handling
        status = 1  # Default to active
        if "status" in event_data:
            try:
                status = int(event_data["status"])
                if status not in [0, 1]:
                    logger.warning(f"⚠️ Invalid status '{status}', using 1 (active)")
                    status = 1
            except (ValueError, TypeError):
                logger.warning(f"⚠️ Non-numeric status '{event_data['status']}', using 1 (active)")
                status = 1

        # ===== STEP 8: CREATE APP USER OBJECT =====
        app_user = {
            "id": user_id
        }
        logger.info(f"👤 Created appUser with ID: {user_id}")

        # ===== STEP 9: BUILD FINAL API EVENT OBJECT =====
        api_event = {
            "id": event_id,
            "startDate": start_date,
            "cronExpression": cron_expression,
            "title": event_data.get("title", "") or "",
            "repeatType": repeat_type,
            "description": description,
            "category": event_data.get("category", "General") or "General",
            "status": status,
            "jobId": event_data.get("jobId", "") or "",
            "appUser": app_user
        }

        # Add medical information if provided
        if medical_id is not None:
            api_event["medical"] = {
                "id": medical_id
            }
            logger.info(f"👨‍👩‍👧‍👦 Added medical with ID: {medical_id}")

        # ===== STEP 10: FINAL VALIDATION AND LOGGING =====

        # Validate critical fields
        if not api_event["title"]:
            logger.warning("⚠️ Event has empty title")

        if not api_event["startDate"]:
            logger.error("❌ Event has empty startDate")

        # ===== STEP 11: CONSISTENCY CHECK =====
        if cron_expression and repeat_type == "ONCE":
            # Double-check consistency between startDate and cron
            try:
                # Extract time from startDate
                startdate_obj = datetime.datetime.fromisoformat(start_date.replace('Z', '+00:00'))
                startdate_time = startdate_obj.strftime("%H:%M")

                # Extract time from cron
                cron_parts = cron_expression.split()
                if len(cron_parts) >= 3:
                    cron_minute = cron_parts[1]
                    cron_hour = cron_parts[2]

                    if cron_minute.isdigit() and cron_hour.isdigit():
                        cron_time = f"{int(cron_hour):02d}:{int(cron_minute):02d}"

                        if startdate_time == cron_time:
                            logger.info(
                                f"✅ CONSISTENCY CHECK PASSED: startDate time ({startdate_time}) matches cron time ({cron_time})")
                        else:
                            if is_update:
                                logger.info(
                                    f"ℹ️ UPDATE CONSISTENCY: startDate time ({startdate_time}) vs cron time ({cron_time}) - Expected for updates")
                            else:
                                logger.error(
                                    f"❌ CREATE CONSISTENCY CHECK FAILED: startDate time ({startdate_time}) ≠ cron time ({cron_time})")

            except Exception as consistency_err:
                logger.warning(f"⚠️ Could not perform consistency check: {consistency_err}")

        # ===== STEP 12: FINAL OUTPUT LOGGING =====
        logger.info(f"🎯 === DATA_MAPPER OUTPUT ===")
        logger.info(f"    Final startDate: {api_event['startDate']}")
        logger.info(f"    Final cronExpression: {api_event['cronExpression']}")
        logger.info(f"    Title: '{api_event['title']}'")
        logger.info(f"    RepeatType: {api_event['repeatType']}")
        logger.info(f"    Category: {api_event['category']}")
        logger.info(f"    Status: {api_event['status']}")
        logger.info(f"    AppUser ID: {api_event['appUser']['id']}")

        # Log full API event for debugging (but truncate long descriptions)
        debug_event = api_event.copy()
        if len(debug_event.get("description", "")) > 100:
            debug_event["description"] = debug_event["description"][:97] + "..."

        logger.debug(f"📤 Complete API event object: {json.dumps(debug_event, default=str, indent=4, ensure_ascii=False)}")

        logger.info(f"=== END DATA_MAPPER ===")

        return api_event

    @staticmethod
    def map_api_event_to_local(api_data: Dict) -> Dict:
        """Chuyển đổi dữ liệu sự kiện từ định dạng API sang định dạng nội bộ - ĐÃ SỬA LỖI"""

        # Xử lý ngày từ startDate
        date = ""
        if api_data.get("startDate"):
            try:
                start_date = datetime.datetime.fromisoformat(api_data["startDate"].replace("Z", "+00:00"))
                date = start_date.strftime("%Y-%m-%d")
            except (ValueError, TypeError):
                logger.warning(f"Unable to parse startDate: {api_data.get('startDate')}")

        # ✅ SỬA: Parse cronExpression an toàn hơn
        time = "00:00"  # Default
        cron_expression = api_data.get("cronExpression", "")

        if cron_expression and cron_expression.strip():
            try:
                # Làm sạch cron expression trước khi parse
                cleaned_cron = cron_expression.strip()

                # Kiểm tra format cơ bản (ít nhất 6 phần)
                cron_parts = cleaned_cron.split()

                if len(cron_parts) >= 6:
                    # Quartz format: second minute hour day-of-month month day-of-week [year]
                    second = cron_parts[0]
                    minute_part = cron_parts[1]
                    hour_part = cron_parts[2]

                    # ✅ Parse minute an toàn
                    minute = 0
                    if minute_part != "*" and minute_part != "?":
                        try:
                            minute = int(minute_part)
                            if minute < 0 or minute > 59:
                                raise ValueError(f"Invalid minute: {minute}")
                        except ValueError:
                            logger.warning(f"Invalid minute part '{minute_part}' in cron '{cron_expression}', using 0")
                            minute = 0

                    # ✅ Parse hour an toàn
                    hour = 0
                    if hour_part != "*" and hour_part != "?":
                        try:
                            hour = int(hour_part)
                            if hour < 0 or hour > 23:
                                raise ValueError(f"Invalid hour: {hour}")
                        except ValueError:
                            logger.warning(f"Invalid hour part '{hour_part}' in cron '{cron_expression}', using 0")
                            hour = 0

                    time = f"{hour:02d}:{minute:02d}"
                    # logger.info(f"Đã trích xuất thời gian từ cronExpression: {time}")

                else:
                    logger.warning(
                        f"CronExpression '{cron_expression}' không đủ số phần (cần ít nhất 6), sử dụng startDate fallback")
                    # Fallback về startDate
                    if api_data.get("startDate"):
                        try:
                            start_date = datetime.datetime.fromisoformat(api_data["startDate"].replace("Z", "+00:00"))
                            time = start_date.strftime("%H:%M")
                        except:
                            time = "00:00"

            except Exception as e:
                logger.error(f"Critical error parsing cronExpression '{cron_expression}': {e}")
                # Fallback về startDate
                if api_data.get("startDate"):
                    try:
                        start_date = datetime.datetime.fromisoformat(api_data["startDate"].replace("Z", "+00:00"))
                        time = start_date.strftime("%H:%M")
                        logger.info(f"Fallback: Using time from startDate: {time}")
                    except:
                        time = "00:00"
                        logger.warning("Both cronExpression and startDate are invalid, using 00:00")

        # Trích xuất danh sách người tham gia từ mô tả nếu có
        description = api_data.get("description", "") or ""  # Đảm bảo không None
        participants = []

        if description and "Người tham gia:" in description:
            parts = description.split("Người tham gia:", 1)
            description = parts[0].strip()
            participants_text = parts[1].strip()
            participants = [p.strip() for p in participants_text.split(",")]

        # ✅ SỬA LỖI: Validate và clean dữ liệu trước khi return
        title = api_data.get("title", "").strip()
        if not title or len(title) > 200:
            logger.warning(f"Event title invalid: '{title}'. Using fallback.")
            title = "Sự kiện không tên"

        # ✅ THÊM: Safe description handling
        if description is None or description == "string":
            description = ""

        return {
            "id": str(api_data.get("id", "")),
            "title": title,
            "date": date,
            "time": time,
            "description": description,  # Đã được xử lý an toàn
            "participants": participants,
            "repeat_type": api_data.get("repeatType", "ONCE"),
            "category": api_data.get("category", "General"),
            "cron_expression": cron_expression,
            "created_by": str(api_data.get("appUser", {}).get("id", "")),
            "created_on": get_hanoi_datetime_iso()
        }


def save_data(file_path, data):
    """
	Thay thế hàm save_data để lưu vào API thay vì file.
	"""
    # Đối với medical_data và events_data, không cần lưu vào file
    # vì dữ liệu đã được lưu qua API
    if "medical_data" in file_path or "events_data" in file_path:
        return True

    temp_file_path = None
    # Đối với các loại dữ liệu khác (ghi chú, lịch sử chat), vẫn lưu vào file
    try:
        os.makedirs(os.path.dirname(file_path) or '.', exist_ok=True)
        temp_file_path = file_path + ".tmp"
        with open(temp_file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        shutil.move(temp_file_path, file_path)
        return True
    except Exception as e:
        logger.error(f"Error saving data to {file_path}: {e}", exc_info=True)
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.remove(temp_file_path)
            except OSError as rm_err:
                logger.error(f"Unable to delete temporary file {temp_file_path}: {rm_err}")
        return False


