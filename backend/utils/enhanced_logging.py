"""
Module Logging Nâng Cao (Enhanced Logging Module)

Cung cấp các tính năng logging nâng cao bao gồm:
- Logging theo ngữ cảnh (contextual logging) với trace ID.
- Đo lường thời gian thực hiện thao tác với các chỉ số chi tiết.
- Lan truyền ngữ cảnh người dùng (user) và phiên làm việc (session).
- Tùy chọn logging theo định dạng JSON có cấu trúc.
- Tích hợp với Opik.
- Xoay vòng log theo ngày với giới hạn kích thước file.
"""


import asyncio
import functools
import json
import logging
import os
import sys
import io
import threading
import time
import uuid

# Force UTF-8 for standard streams on Windows to handle Vietnamese/Unicode characters
if sys.platform.startswith('win'):
    if hasattr(sys.stdout, 'buffer'):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    if hasattr(sys.stderr, 'buffer'):
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.config.constants import get_logs_dir
from backend.utils.timezone_utils import get_hanoi_now, get_hanoi_date_string

# Context variables for trace propagation
trace_id_var: ContextVar[str] = ContextVar('trace_id', default='')
user_id_var: ContextVar[str] = ContextVar('user_id', default='')
session_id_var: ContextVar[str] = ContextVar('session_id', default='')
version_var: ContextVar[str] = ContextVar('version', default='')
chat_type_var: ContextVar[str] = ContextVar('chat_type', default='')
operation_stack: ContextVar[List[str]] = ContextVar('operation_stack', default=[])

# Constants
DEFAULT_LOG_LEVEL = os.environ.get('LOG_LEVEL') or 'INFO'
DEFAULT_MAX_BYTES = int(os.environ.get('LOG_MAX_MB') or '10') * 1024 * 1024  # Default 10MB
DEFAULT_LOG_DIR = get_logs_dir()  # Use logs directory from constants
DEFAULT_BACKUP_COUNT = int(os.environ.get('LOG_BACKUP_COUNT') or '10')
DEFAULT_RETENTION_DAYS = int(os.environ.get('LOG_RETENTION_DAYS') or '30')
PII_REDACTION_ENABLED = (os.environ.get('LOG_REDACT_PII') or 'false').lower() == 'true'

# Color codes for console output
COLOR_CODES = {
    'DEBUG': '\033[36m',    # Cyan
    'INFO': '\033[32m',     # Green
    'WARNING': '\033[33m',  # Yellow
    'ERROR': '\033[31m',    # Red
    'CRITICAL': '\033[1;31m', # Bold Red
    'RESET': '\033[0m',
    'BOLD': '\033[1m',
    'MAGENTA': '\033[35m',
    'GRAY': '\033[90m',
}

# Icons for different log levels and events
IS_WINDOWS = sys.platform.startswith('win')

if IS_WINDOWS:
    ICONS = {
        'DEBUG': 'D',
        'INFO': 'I',
        'WARNING': 'W',
        'ERROR': 'E',
        'CRITICAL': 'C',
        'REQUEST': 'R',
        'SUCCESS': 'S',
        'FAILURE': 'F',
        'TIMING': 'T',
        'DATABASE': 'DB',
        'AGENT': 'A',
        'TOOL': 'T',
    }
else:
    ICONS = {
        'DEBUG': '🔍',
        'INFO': '💡',
        'WARNING': '⚠️',
        'ERROR': '❌',
        'CRITICAL': '🚨',
        'REQUEST': '🌐',
        'SUCCESS': '✅',
        'FAILURE': '💔',
        'TIMING': '⏱️',
        'DATABASE': '💾',
        'AGENT': '🤖',
        'TOOL': '🛠️',
    }


# class CustomJsonEncoder(json.JSONEncoder):
#     """
#     Custom JSON encoder that properly handles non-ASCII characters like Vietnamese text
#     and other complex objects like exceptions.
#     """
#     def default(self, obj):
#         try:
#             if isinstance(obj, Exception):
#                 return str(obj)
#             if hasattr(obj, 'to_dict'):
#                 return obj.to_dict()
#             return super().default(obj)
#         except TypeError:
#             return str(obj)

class ContextAwareJsonFormatter(logging.Formatter):
    """
    JSON formatter that automatically includes trace/user/session context
    when available in the current execution context.
    """
    
    def __init__(self, redact_pii=PII_REDACTION_ENABLED):
        super().__init__()
        self.redact_pii = redact_pii
        # self.encoder = CustomJsonEncoder(ensure_ascii=False)
        
    def format(self, record):
        # Start with standard record attributes
        log_data = {
            'timestamp': datetime.fromtimestamp(record.created).strftime('%Y-%m-%d %H:%M:%S.%f')[:-3],
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'path': f"{record.pathname}:{record.lineno}",
        }
        
        # Add trace context if available
        trace_id = trace_id_var.get()
        if trace_id:
            log_data['trace_id'] = trace_id
            
        # Add user context if available
        user_id = user_id_var.get()
        if user_id:
            log_data['user_id'] = user_id
            
        # Add session context if available
        session_id = session_id_var.get()
        if session_id:
            log_data['session_id'] = session_id
            
        # Add version context if available
        version = version_var.get()
        if version:
            log_data['version'] = version
            
        # Add chat_type context if available
        chat_type = chat_type_var.get()
        if chat_type:
            log_data['chat_type'] = chat_type
            
        # Add any extra attributes from the record
        if hasattr(record, 'duration_ms'):
            log_data['duration_ms'] = record.duration_ms
            
        if hasattr(record, 'op_name'):
            log_data['op_name'] = record.op_name
        
        # Add operation call stack if it exists
        try:
            op_stack = operation_stack.get()
            if op_stack:
                log_data['op_stack'] = op_stack
        except (LookupError, ValueError):
            pass
            
        if hasattr(record, 'status'):
            log_data['status'] = record.status
        
        # Add event type for standardized filtering
        if not 'event' in log_data and hasattr(record, 'event'):
            log_data['event'] = record.event
            
        # Add any custom fields passed via extra
        if hasattr(record, 'extra_fields') and record.extra_fields:
            log_data.update(record.extra_fields)
            
        # Redact PII if enabled
        if self.redact_pii:
            # TODO: Implement PII redaction logic
            # This is a placeholder for actual PII redaction
            pass
        
        # return json.dumps(log_data, cls=CustomJsonEncoder, ensure_ascii=False)
        # return json.dumps(log_data, cls=CustomJsonEncoder, ensure_ascii=False)
        return json.dumps(log_data, ensure_ascii=False)


class MainLogHandler(logging.Handler):
    """
    Main logging handler that writes to backend.log and automatically backs up to 
    date-specific files when the main file exceeds size limits or at end of day.
    
    This handler creates:
    - backend.log (main active log file)
    - YYYY-MM-DD.1.log, YYYY-MM-DD.2.log, etc. (backup files for each day)
    
    When backend.log exceeds max_bytes or day changes, it's moved to a backup file
    with the current date and incremental number.
    """
    def __init__(self, log_dir, encoding='utf8', max_bytes=DEFAULT_MAX_BYTES,
                 max_files_per_day=DEFAULT_BACKUP_COUNT, retention_days=DEFAULT_RETENTION_DAYS):
        super().__init__()
        self.log_dir = Path(log_dir)
        self.encoding = encoding
        self.max_bytes = max_bytes
        self.max_files_per_day = max_files_per_day
        self.retention_days = retention_days
        self.lock = threading.RLock()
        
        # Ensure log directory exists
        self.log_dir.mkdir(exist_ok=True, parents=True)
        
        # Main log file path
        self.main_log_path = self.log_dir / "backend.log"
        
        # Track the last rollover date to detect day changes
        self.last_rollover_date = get_hanoi_date_string()
        
        # Initialize the stream
        self.stream = None
        self._open_stream()
    
    def _open_stream(self):
        """Open the main log file stream"""
        if self.stream:
            self.stream.close()
        
        try:
            self.stream = open(self.main_log_path, 'a', encoding=self.encoding)
        except IOError as e:
            # If we can't open the main log file, try to create it
            try:
                self.stream = open(self.main_log_path, 'w', encoding=self.encoding)
            except IOError:
                # Fall back to stderr if we can't create the log file
                self.stream = sys.stderr
    
    def _get_next_backup_number(self, date_str):
        """
        Get the next available backup number for the given date.
        Logic: .1 is oldest, highest number is newest.
        When max files reached, rotate: .1 gets deleted, .2 becomes .1, etc.
        """
        # First check if we have space for a new file
        for i in range(1, self.max_files_per_day + 1):
            backup_path = self.log_dir / f"{date_str}.{i}.log"
            if not backup_path.exists():
                return i
        
        # If we've reached the maximum number of files per day, rotate them
        # Delete .1 (oldest), move .2 to .1, .3 to .2, etc.
        self._rotate_backup_files(date_str)
        
        # Now the highest number slot is available
        return self.max_files_per_day
    
    def _rotate_backup_files(self, date_str):
        """
        Rotate backup files: delete .1, move .2→.1, .3→.2, etc.
        This keeps .1 as the oldest and highest number as newest.
        """
        try:
            # Delete the oldest file (.1)
            oldest_file = self.log_dir / f"{date_str}.1.log"
            if oldest_file.exists():
                oldest_file.unlink()
            
            # Move each file down by one number: .2→.1, .3→.2, etc.
            for i in range(2, self.max_files_per_day + 1):
                current_file = self.log_dir / f"{date_str}.{i}.log"
                if current_file.exists():
                    target_file = self.log_dir / f"{date_str}.{i-1}.log"
                    current_file.rename(target_file)
                    
        except (OSError, IOError) as e:
            # If rotation fails, just proceed - the backup will overwrite an existing file
            print(f"Warning: Could not rotate backup files: {e}")
    
    def _should_rollover(self):
        """Check if rollover should occur - either due to time or size"""
        current_date = get_hanoi_date_string()
        
        # Check for day change
        if current_date != self.last_rollover_date:
            return True, 'time'
        
        # Check for size limit
        try:
            if self.stream and hasattr(self.stream, 'tell'):
                current_size = self.stream.tell()
                if current_size >= self.max_bytes:
                    return True, 'size'
        except (OSError, IOError):
            # If we can't get file size, don't rollover
            pass
        
        return False, None
    
    def _do_rollover(self, rollover_type):
        """Perform the rollover operation"""
        current_date = get_hanoi_date_string()
        
        # Close current stream
        if self.stream and self.stream != sys.stderr:
            self.stream.close()
            self.stream = None
        
        # Only move the file if it exists and has content
        if self.main_log_path.exists() and self.main_log_path.stat().st_size > 0:
            # For time rollover, use the previous date; for size rollover, use current date
            backup_date = self.last_rollover_date if rollover_type == 'time' else current_date
            
            # Get next backup number for this date
            backup_number = self._get_next_backup_number(backup_date)
            backup_path = self.log_dir / f"{backup_date}.{backup_number}.log"
            
            try:
                # Move the main log to backup
                # No need to check if backup_path exists since _get_next_backup_number handles rotation
                self.main_log_path.rename(backup_path)
                print(f"Log rollover ({rollover_type}): Moved backend.log to {backup_path.name}")
                
            except (OSError, IOError) as e:
                # If we can't move the file, try to create a new main log anyway
                print(f"Warning: Could not move log file during rollover: {e}")
        
        # Update the last rollover date
        self.last_rollover_date = current_date
        
        # Open new main log file
        self._open_stream()
        
        # Clean up old files periodically
        self._cleanup_old_logs()
    
    def _cleanup_old_logs(self):
        """Clean up log files older than retention_days"""
        if self.retention_days <= 0:
            return
        
        try:
            from datetime import timedelta
            import re
            
            # Only run cleanup once per day to avoid performance impact
            cleanup_marker_file = self.log_dir / '.last_cleanup_check'
            today_str = get_hanoi_date_string()
            
            # Check if we already ran cleanup today
            if cleanup_marker_file.exists():
                try:
                    last_cleanup_date = cleanup_marker_file.read_text().strip()
                    if last_cleanup_date == today_str:
                        return  # Already cleaned up today
                except (IOError, OSError):
                    pass  # If we can't read the marker, proceed with cleanup
            
            # Calculate cutoff date
            cutoff_date = get_hanoi_now() - timedelta(days=self.retention_days)
            cutoff_date_str = cutoff_date.strftime('%Y-%m-%d')
            
            # Pattern to match backup log files: YYYY-MM-DD.N.log
            log_pattern = re.compile(r'^(\d{4}-\d{2}-\d{2})\.(\d+)\.log$')
            
            # Find and remove old log files
            removed_count = 0
            try:
                for file_path in self.log_dir.iterdir():
                    if file_path.is_file():
                        match = log_pattern.match(file_path.name)
                        if match:
                            file_date = match.group(1)
                            if file_date < cutoff_date_str:
                                try:
                                    file_path.unlink()
                                    removed_count += 1
                                except OSError:
                                    continue
                
                # Update cleanup marker file
                try:
                    cleanup_marker_file.write_text(today_str)
                except (IOError, OSError):
                    pass  # If we can't write the marker, it's not critical
                
                # Log cleanup result if any files were removed
                if removed_count > 0:
                    print(f"Log cleanup: Removed {removed_count} old backup log files older than {self.retention_days} days")
                    
            except OSError:
                pass  # If we can't list the directory, skip cleanup
                
        except Exception:
            pass  # Don't let cleanup errors affect logging
    
    def emit(self, record):
        """Emit a log record"""
        try:
            self.lock.acquire()
            
            # Check if we need to rollover
            should_rollover, rollover_type = self._should_rollover()
            if should_rollover:
                self._do_rollover(rollover_type)
            
            # Format and write the record
            if self.stream:
                msg = self.format(record)
                self.stream.write(msg + '\n')
                self.stream.flush()
                
        except Exception:
            self.handleError(record)
        finally:
            self.lock.release()
    
    def close(self):
        """Close the handler"""
        try:
            self.lock.acquire()
            if self.stream and self.stream != sys.stderr:
                self.stream.close()
                self.stream = None
        finally:
            self.lock.release()
        super().close()

class DailyRotatingBytesHandler(TimedRotatingFileHandler):
    """
    Combines TimedRotatingFileHandler (daily) with BytesHandler logic
    to ensure both time and size-based rotation.
    
    This handler creates log files with format:
    - YYYY-MM-DD.log (primary daily log)
    - YYYY-MM-DD.1.log, YYYY-MM-DD.2.log, etc. (for size-based rollovers)
    """
    def __init__(self, filename, encoding='utf8', max_bytes=DEFAULT_MAX_BYTES,
                 backup_count=DEFAULT_BACKUP_COUNT, when='midnight', retention_days=DEFAULT_RETENTION_DAYS):
        self.max_bytes = max_bytes
        self.retention_days = retention_days
        self.lock = threading.RLock()  # Reentrant lock for thread safety
        
        # Ensure log directory exists
        log_dir = os.path.dirname(filename)
        if log_dir:  # Only create if there's a directory path
            os.makedirs(log_dir, exist_ok=True)
        
        # Convert filename to YYYY-MM-DD.log format if it doesn't already have that pattern
        dirname = os.path.dirname(filename)
        today_str = get_hanoi_date_string()
        self.base_filename_pattern = os.path.join(dirname, f"{today_str}")
        
        # Start with the primary daily log
        primary_filename = f"{self.base_filename_pattern}.log"
        
        super().__init__(
            filename=primary_filename,
            when=when,
            backupCount=backup_count,
            encoding=encoding
        )
        
    def shouldRollover(self, record):
        """Check if rollover should occur - either due to time or size"""
        # First check if time rollover is needed
        time_rollover = super().shouldRollover(record)
        if time_rollover:
            # Mark this as a time rollover for doRollover() to handle correctly
            self._is_time_rollover = True
            return True
            
        # Check if size rollover is needed
        try:
            self.lock.acquire()
            if self.stream is None:
                self.stream = self._open()
            size_rollover = self.stream.tell() >= self.max_bytes
            if size_rollover:
                # Mark this as a size rollover
                self._is_time_rollover = False
            return size_rollover
        except Exception:
            return False
        finally:
            self.lock.release()
        
    def emit(self, record):
        """
        Emit with size check - if current log is too big, force rotation
        """
        try:
            self.lock.acquire()
            if self.shouldRollover(record):
                self.doRollover()
            super().emit(record)
        except Exception:
            self.handleError(record)
        finally:
            self.lock.release()
            
    def doRollover(self):
        """
        Custom rollover that handles both time and size-based rollovers
        with consistent naming scheme
        """
        if self.stream:
            self.stream.close()
            self.stream = None
            
        # Handle time-based rollover (new day)
        current_time = int(time.time())
        today_str = get_hanoi_date_string()
        dirname = os.path.dirname(self.baseFilename)
        new_base_pattern = os.path.join(dirname, f"{today_str}")
        new_primary_filename = f"{new_base_pattern}.log"
        
        # Check if this was triggered by time rollover using our flag
        is_time_rollover = getattr(self, '_is_time_rollover', False)
        
        # Also check if the filename pattern changed (fallback detection)
        if not is_time_rollover:
            is_time_rollover = (new_primary_filename != self.baseFilename)
        
        if is_time_rollover:
            # Time-based rollover (new day) - just update to new filename
            self.base_filename_pattern = new_base_pattern
            self.baseFilename = new_primary_filename
            # Don't rename anything - just start fresh for the new day
            print(f"Log rollover: Starting new day log file: {self.baseFilename}")
        else:
            # Size-based rollover (same day, file too big)
            # Find the next available number for the size-based rollover
            counter = 1
            while os.path.exists(f"{self.base_filename_pattern}.{counter}.log"):
                counter += 1
                
            # Rename the current file to the next available number
            if os.path.exists(self.baseFilename):   
                rollover_name = f"{self.base_filename_pattern}.{counter}.log"
                try:
                    os.rename(self.baseFilename, rollover_name)
                    print(f"Log rollover: Moved full log to: {rollover_name}")
                except FileNotFoundError:
                    # Log file might have been deleted by external process
                    pass
                
        # Create a new base log file
        self.stream = self._open()
        
        # Reset the rollover flag
        self._is_time_rollover = False
        
        # Check if we need to delete old backup logs (only for size rollovers)
        if not is_time_rollover and self.backupCount > 0:
            # Get all backup files
            dir_name = os.path.dirname(self.baseFilename)
            base_name = os.path.basename(self.base_filename_pattern)
            
            # Get all backup files of format YYYY-MM-DD.N.log
            backup_files = [f for f in os.listdir(dir_name) 
                           if f.startswith(base_name) and f != os.path.basename(self.baseFilename)]
            
            # Sort by creation time (oldest first)
            backup_files.sort(key=lambda x: os.path.getctime(os.path.join(dir_name, x)))
            
            # Remove older files beyond backup count
            if len(backup_files) > self.backupCount:
                for old_file in backup_files[:len(backup_files) - self.backupCount]:
                    try:
                        os.remove(os.path.join(dir_name, old_file))
                    except FileNotFoundError:
                        # File might have been removed by another process
                        pass
        
        # Clean up old log files beyond retention period (regardless of rollover type)
        self._cleanup_old_logs()

    def _cleanup_old_logs(self):
        """
        Clean up log files older than retention_days.
        Only runs cleanup periodically to avoid performance impact.
        """
        if self.retention_days <= 0:
            return
            
        try:
            from datetime import timedelta
            import re
            
            # Only run cleanup once per day to avoid performance impact
            cleanup_marker_file = os.path.join(os.path.dirname(self.baseFilename), '.last_cleanup_check')
            today_str = get_hanoi_date_string()
            
            # Check if we already ran cleanup today
            if os.path.exists(cleanup_marker_file):
                try:
                    with open(cleanup_marker_file, 'r') as f:
                        last_cleanup_date = f.read().strip()
                        if last_cleanup_date == today_str:
                            return  # Already cleaned up today
                except (IOError, OSError):
                    pass  # If we can't read the marker, proceed with cleanup
            
            # Calculate cutoff date
            cutoff_date = get_hanoi_now() - timedelta(days=self.retention_days)
            cutoff_date_str = cutoff_date.strftime('%Y-%m-%d')
            
            # Get log directory
            dir_name = os.path.dirname(self.baseFilename)
            
            # Pattern to match log files: YYYY-MM-DD.log or YYYY-MM-DD.N.log
            log_pattern = re.compile(r'^(\d{4}-\d{2}-\d{2})(?:\.(\d+))?\.log$')
            
            # Find and remove old log files
            removed_count = 0
            try:
                for filename in os.listdir(dir_name):
                    match = log_pattern.match(filename)
                    if match:
                        file_date = match.group(1)
                        if file_date < cutoff_date_str:
                            # File is older than retention period
                            try:
                                os.remove(os.path.join(dir_name, filename))
                                removed_count += 1
                            except OSError:
                                # Skip files that can't be deleted
                                continue
                                
                # Update cleanup marker file
                try:
                    with open(cleanup_marker_file, 'w') as f:
                        f.write(today_str)
                except (IOError, OSError):
                    pass  # If we can't write the marker, it's not critical
                    
                # Log cleanup result if any files were removed
                if removed_count > 0:
                    print(f"Log cleanup: Removed {removed_count} old log files older than {self.retention_days} days")
                    
            except OSError:
                # If we can't list the directory, skip cleanup
                pass
                    
        except Exception as e:
            # Don't let cleanup errors affect logging
            pass


def generate_trace_id() -> str:
    """Generate a unique trace ID for request tracking"""
    return str(uuid.uuid4())


def set_context(trace_id: Optional[str] = None,
               user_id: Optional[str] = None,
               session_id: Optional[str] = None,
               version: Optional[str] = None,
               chat_type: Optional[str] = None) -> Dict[str, str]:
    """
    Set context variables for the current execution context.
    Returns the previous values in case you need to restore them.
    """
    previous = {
        'trace_id': trace_id_var.get(),
        'user_id': user_id_var.get(),
        'session_id': session_id_var.get(),
        'version': version_var.get(),
        'chat_type': chat_type_var.get(),
    }
    
    if trace_id is not None:
        trace_id_var.set(trace_id)
    if user_id is not None:
        user_id_var.set(user_id)
    if session_id is not None:
        session_id_var.set(session_id)
    if version is not None:
        version_var.set(version)
    if chat_type is not None:
        chat_type_var.set(chat_type)
    
    return previous


@contextmanager
def log_context(trace_id: Optional[str] = None,
               user_id: Optional[str] = None,
               session_id: Optional[str] = None):
    """
    Context manager to set and restore context variables.
    Usage:
        with log_context(trace_id='123', user_id='user1'):
            logger.info("This log will have the context")
    """
    # Save current context
    old_trace_id = trace_id_var.get()
    old_user_id = user_id_var.get()
    old_session_id = session_id_var.get()
    
    # Set new context
    if trace_id is not None:
        trace_id_var.set(trace_id)
    if user_id is not None:
        user_id_var.set(user_id)
    if session_id is not None:
        session_id_var.set(session_id)
    
    try:
        yield
    finally:
        # Restore old context
        trace_id_var.set(old_trace_id)
        user_id_var.set(old_user_id)
        session_id_var.set(old_session_id)


def push_operation(op_name: str):
    """Add an operation to the operation stack for nested operation tracking"""
    try:
        stack = operation_stack.get()
        new_stack = stack + [op_name]
        operation_stack.set(new_stack)
        return len(new_stack) - 1  # Return index of this operation in the stack
    except (LookupError, ValueError):
        operation_stack.set([op_name])
        return 0

def pop_operation(index=None):
    """Remove the most recent operation (or operation at specific index) from the stack"""
    try:
        stack = operation_stack.get()
        if not stack:
            return
            
        if index is None or index >= len(stack) - 1:
            # Just pop the last item
            new_stack = stack[:-1]
        else:
            # Remove item at specific index and all items after it
            new_stack = stack[:index]
            
        operation_stack.set(new_stack)
    except (LookupError, ValueError):
        pass

@contextmanager
def log_timing(logger, op_name: str, extra_fields: Dict[str, Any] = None, 
               log_level: str = 'info', event: str = 'timing'):
    """
    Context manager to measure and log operation duration.
    
    Args:
        logger: The logger to use
        op_name: The name of the operation being timed
        extra_fields: Additional fields to include in the log
        log_level: The level to log at ('info', 'debug', etc.)
        event: Event type for filtering/aggregation
        
    Usage:
        with log_timing(logger, "database_query"):
            result = db.execute(query)
    """
    start_time = time.time()
    status = "success"
    stack_index = push_operation(op_name)
    
    try:
        yield
    except Exception as e:
        status = "error"
        # Re-raise the exception to be handled by caller
        raise
    finally:
        end_time = time.time()
        duration_ms = round((end_time - start_time) * 1000, 2)
        
        # Prepare extra fields
        fields = {
            'start_time': datetime.fromtimestamp(start_time).strftime('%Y-%m-%d %H:%M:%S.%f')[:-3],
            'end_time': datetime.fromtimestamp(end_time).strftime('%Y-%m-%d %H:%M:%S.%f')[:-3],
            'event': event,
        }
        
        if extra_fields:
            fields.update(extra_fields)
            
        extra = {
            'extra_fields': fields,
            'op_name': op_name,
            'duration_ms': duration_ms,
            'status': status,
            'event': event
        }
        
        # Log with all context
        log_fn = getattr(logger, log_level.lower())
        log_fn(f"Operation timing: {op_name} took {duration_ms}ms ({status})", extra=extra)
        
        # Pop this operation from the stack
        pop_operation(stack_index)


def setup_enhanced_logging(
    structured_json: bool = False,
    console_output: bool = True,
    file_output: bool = True,
    log_level: str = DEFAULT_LOG_LEVEL,
    log_dir: str = DEFAULT_LOG_DIR,
    max_bytes: int = DEFAULT_MAX_BYTES,
    backup_count: int = DEFAULT_BACKUP_COUNT,
    retention_days: int = DEFAULT_RETENTION_DAYS,
    redact_pii: bool = PII_REDACTION_ENABLED
):
    """
    Set up enhanced logging system with the specified configuration.

    Uses a main backend.log file that automatically backs up to date-specific files
    (YYYY-MM-DD.1.log, YYYY-MM-DD.2.log, etc.) when size limits are exceeded or 
    at end of day. Maximum 100 backup files per day (configurable via LOG_MAX_FILES_PER_DAY).
    
    Args:
        structured_json: Whether to use structured JSON logging
        console_output: Whether to output logs to console
        file_output: Whether to output logs to files
        log_level: Log level (DEBUG, INFO, WARNING, ERROR)
        log_dir: Directory to store log files
        max_bytes: Maximum bytes per log file before rollover
        backup_count: Maximum number of backup log files to keep per day (env: LOG_MAX_FILES_PER_DAY)
        retention_days: Number of days to keep log files (0 = keep forever)
        redact_pii: Whether to redact PII from logs
    """
    # Get log level from string or environment
    log_level = os.environ.get('LOG_LEVEL', log_level)
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)
    
    # Define a StandardFormatter class that follows the standard: 
    # appender.loggerRequest.layout.pattern = %d{yyyy-MM-dd HH:mm:ss.SSS} [%5processId] %6level [%18t] %40c{1}:%4L - %msg%n
    class StandardFormatter(logging.Formatter):
        """
        Standard formatter that follows the pattern:
        %d{yyyy-MM-dd HH:mm:ss.SSS} [%5processId] %6level [%18t] %40c{1}:%4L - %msg%n
        
        Also includes context variables like trace_id, user_id, session_id as in ContextAwareJsonFormatter
        """
        def __init__(self):
            # Format matches the specified pattern:
            # %d{yyyy-MM-dd HH:mm:ss.SSS} [%5processId] %6level [%18t] %40c{1}:%4L - %msg%n
            super().__init__(
                fmt='%(asctime)s.%(msecs)03d [%(process)5d] %(levelname)-8s [%(threadName).15s] %(name)-25s:%(lineno)4d - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
        
        def format(self, record):
            # Truncate milliseconds to 3 digits
            if self.datefmt and '%f' in self.datefmt:
                record.asctime = datetime.fromtimestamp(record.created).strftime(self.datefmt)[:-3]
            
            # Format the record with the standard formatter
            formatted_msg = super().format(record)
            
            # Add context information if available
            context_parts = []
            
            # Add trace context if available
            trace_id = trace_id_var.get()
            if trace_id:
                context_parts.append(f"trace_id={trace_id}")
                
            # Add user context if available
            user_id = user_id_var.get()
            if user_id:
                context_parts.append(f"user_id={user_id}")
                
            # Add session context if available
            session_id = session_id_var.get()
            if session_id:
                context_parts.append(f"session_id={session_id}")
            
            # Add operation stack if available
            try:
                op_stack = operation_stack.get()
                if op_stack:
                    context_parts.append(f"op_stack={','.join(op_stack)}")
            except (LookupError, ValueError):
                pass
                
            # Add any extra attributes from the record
            if hasattr(record, 'duration_ms'):
                context_parts.append(f"duration_ms={record.duration_ms}")
                
            if hasattr(record, 'op_name'):
                context_parts.append(f"op_name={record.op_name}")
                
            if hasattr(record, 'status'):
                context_parts.append(f"status={record.status}")
            
            # Add event type for standardized filtering
            if hasattr(record, 'event'):
                context_parts.append(f"event={record.event}")
            
            # Add any custom fields passed via extra
            if hasattr(record, 'extra_fields') and record.extra_fields:
                for key, value in record.extra_fields.items():
                    # Skip complex objects, convert to string
                    if isinstance(value, (dict, list)):
                        continue
                    context_parts.append(f"{key}={value}")
            
            # Append context info if we have any
            if context_parts:
                formatted_msg += f" [{' '.join(context_parts)}]"
                
            return formatted_msg

    class ColoredStandardFormatter(StandardFormatter):
        """
        Standard formatter with ANSI colors and icons for console output.
        """
        def format(self, record):
            level = record.levelname
            color = COLOR_CODES.get(level, COLOR_CODES['RESET'])
            reset = COLOR_CODES['RESET']
            bold = COLOR_CODES['BOLD']
            gray = COLOR_CODES['GRAY']
            
            # Determine icon and if it's a request
            icon = ICONS.get(level, 'M' if IS_WINDOWS else '📝')
            is_request = False
            event = str(getattr(record, 'event', ''))
            
            if 'request_start' in event:
                icon = ("REQ " if IS_WINDOWS else "🚀 ") + ICONS['REQUEST']
                is_request = True
            elif 'request_end' in event:
                icon = ("OK  " if IS_WINDOWS else "✨ ") + ICONS['SUCCESS']
                is_request = True
            elif 'agent' in event:
                icon = ICONS['AGENT']
            elif 'tool' in event:
                icon = ICONS['TOOL']
            
            # Time and process info
            asctime = datetime.fromtimestamp(record.created).strftime('%Y-%m-%d %H:%M:%S')
            msecs = f"{int(record.msecs):03d}"
            
            # Standard parts
            thread_name = f"{record.threadName[:10]:>10s}"
            logger_name = f"{record.name[-20:]:>20s}"
            
            # Prefix: Time [PID] ICON LEVEL [Thread] Logger:Line - 
            prefix = f"{gray}{asctime}.{msecs}{reset} [{gray}{record.process:5d}{reset}] {bold}{color}{icon} {level:7s}{reset} [{gray}{thread_name}{reset}] {gray}{logger_name}:{record.lineno:3d}{reset} -"
            
            # Message and Context
            # We call StandardFormatter.format but we need to remove its prefix
            # Actually, it's easier to just build the context string ourselves
            
            message = record.getMessage()
            
            # Add context parts (copied from StandardFormatter logic)
            context_parts = []
            trace_id = trace_id_var.get()
            if trace_id: context_parts.append(f"trace_id={trace_id}")
            user_id = user_id_var.get()
            if user_id: context_parts.append(f"user_id={user_id}")
            session_id = session_id_var.get()
            if session_id: context_parts.append(f"session_id={session_id}")
            
            try:
                op_stack = operation_stack.get()
                if op_stack: context_parts.append(f"op_stack={','.join(op_stack)}")
            except (LookupError, ValueError): pass
            
            if hasattr(record, 'duration_ms'): context_parts.append(f"duration_ms={record.duration_ms}")
            if hasattr(record, 'status'): context_parts.append(f"status={record.status}")
            if hasattr(record, 'event'): context_parts.append(f"event={record.event}")
            
            context_str = f" {gray}[{' '.join(context_parts)}]{reset}" if context_parts else ""
            
            full_msg = f"{prefix} {message}{context_str}"
            
            # Make request logs REALLY stand out
            if is_request:
                line = f"{color}{'=' * 60}{reset}"
                full_msg = f"\n{line}\n{bold}{full_msg}{reset}\n{line}"
            
            return full_msg

    # Create formatter
    if structured_json:
        formatter = ContextAwareJsonFormatter(redact_pii=redact_pii)
    else:
        formatter = StandardFormatter()
    
    # Get root logger
    root = logging.getLogger()
    root.setLevel(numeric_level)
    
    # Remove all handlers before adding new ones to avoid duplicate logs
    if root.hasHandlers():
        root.handlers.clear()
    
    # Add console handler if requested
    if console_output:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(numeric_level)
        
        if structured_json:
            console_formatter = ContextAwareJsonFormatter(redact_pii=redact_pii)
        else:
            console_formatter = ColoredStandardFormatter()
            
        console_handler.setFormatter(console_formatter)
        root.addHandler(console_handler)
        
        # Ensure process ID is available for the formatter
        logging.Formatter.default_msec_format = '%s.%03d'
    
    # Add file handler if requested
    if file_output:
        # Create main log handler with backend.log and date-specific backups
        file_handler = MainLogHandler(
            log_dir=log_dir,
            max_bytes=max_bytes,
            max_files_per_day=backup_count,
            retention_days=retention_days,
            encoding='utf-8'  # Ensure proper encoding for Vietnamese characters
        )
        file_handler.setLevel(numeric_level)
        
        # Use the same formatter for consistency across console and file outputs
        file_handler.setFormatter(formatter)
        root.addHandler(file_handler)
        
    # Configure standard library loggers to use our formatters and propagate
    for logger_name in ['uvicorn', 'uvicorn.access', 'uvicorn.error', 'fastapi']:
        module_logger = logging.getLogger(logger_name)
        module_logger.handlers = []
        module_logger.propagate = True
        module_logger.setLevel(numeric_level)
            
    # Return configuration for reference
    return {
        'level': log_level,
        'structured': structured_json,
        'console': console_output,
        'file': file_output,
        'max_bytes': max_bytes,
        'backup_count': backup_count,
        'retention_days': retention_days,
        'log_dir': str(log_dir)
    }


def get_logger(name: str):
    """
    Get a logger for a module by name.
    This is a drop-in replacement for the standard logging.getLogger().
    """
    return logging.getLogger(name)


def log_operation(logger, op_name: str, extra_fields: Dict[str, Any] = None, 
                  log_level: str = 'info', event: str = 'timing'):
    """
    Decorator for logging operation execution time.
    
    Usage:
        @log_operation(logger, "fetch_data")
        def fetch_data(user_id):
            # function body
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            with log_timing(logger, op_name, extra_fields, log_level, event):
                return func(*args, **kwargs)
        return wrapper
    return decorator


def log_agent_call(logger):
    """
    Decorator specifically for agent run/arun methods to track execution time
    and propagate trace context.
    
    Usage:
        @log_agent_call(logger)
        def run(self, state: HouseholdState):
            # agent run implementation
    """
    def decorator(func):
        @functools.wraps(func)
        async def async_wrapper(self, state, *args, **kwargs):
            # Extract context from state
            context = extract_household_state_context(state)
            agent_name = getattr(self, 'name', self.__class__.__name__)
            
            # Set context for this execution
            previous_context = set_context(**context)
            
            # Prepare extra fields
            extra_fields = {
                'agent_name': agent_name,
                'user_input': getattr(state, 'user_input', '')[:100] + '...' if getattr(state, 'user_input', '') and len(getattr(state, 'user_input', '')) > 100 else getattr(state, 'user_input', ''),
                'event': 'agent_execution'
            }
            
            # Start tracking this agent call
            step_id = -1
            try:
                from backend.utils.graph_execution_tracker import get_execution_tracker
                tracker = get_execution_tracker()
                
                # Prepare input data for tracking
                input_data = {
                    'user_input': getattr(state, 'user_input', ''),
                    'session_id': getattr(state, 'session_id', ''),
                    'current_app_user_id': getattr(state, 'current_app_user_id', ''),
                    'messages_count': len(getattr(state, 'messages', []))
                }
                
                step_id = tracker.start_step(agent_name, 'agent_call', input_data)
            except Exception as e:
                logger.warning(f"Failed to start agent tracking: {e}")
            
            with log_timing(logger, f"agent_call.{agent_name}", extra_fields=extra_fields):
                try:
                    result = await func(self, state, *args, **kwargs)
                    
                    # End tracking with success
                    if step_id != -1:
                        try:
                            output_data = {
                                'result': result.get('result', '') if isinstance(result, dict) else str(result),
                                'agent': result.get('agent', agent_name) if isinstance(result, dict) else agent_name
                            }
                            tracker.end_step(step_id, output_data)
                        except Exception as e:
                            logger.warning(f"Failed to end agent tracking: {e}")
                    
                    logger.info(f"Agent {agent_name} executed successfully", 
                               extra={'extra_fields': {'event': 'agent_success', 'agent_name': agent_name}})
                    return result
                except Exception as e:
                    # End tracking with error
                    if step_id != -1:
                        try:
                            output_data = {'error': str(e)}
                            tracker.end_step(step_id, output_data)
                        except Exception as track_e:
                            logger.warning(f"Failed to end agent tracking on error: {track_e}")
                    
                    logger.error(f"Agent {agent_name} failed: {str(e)}", exc_info=True,
                                extra={'extra_fields': {'event': 'agent_error', 'agent_name': agent_name}})
                    raise
            
        @functools.wraps(func)
        def sync_wrapper(self, state, *args, **kwargs):
            # Extract context from state
            context = extract_household_state_context(state)
            agent_name = getattr(self, 'name', self.__class__.__name__)
            
            # Set context for this execution
            previous_context = set_context(**context)
            
            # Prepare extra fields
            extra_fields = {
                'agent_name': agent_name,
                'user_input': getattr(state, 'user_input', '')[:100] + '...' if getattr(state, 'user_input', '') and len(getattr(state, 'user_input', '')) > 100 else getattr(state, 'user_input', ''),
                'event': 'agent_execution'
            }
            
            # Start tracking this agent call
            step_id = -1
            try:
                from backend.utils.graph_execution_tracker import get_execution_tracker
                tracker = get_execution_tracker()
                
                # Prepare input data for tracking
                input_data = {
                    'user_input': getattr(state, 'user_input', ''),
                    'session_id': getattr(state, 'session_id', ''),
                    'current_app_user_id': getattr(state, 'current_app_user_id', ''),
                    'messages_count': len(getattr(state, 'messages', []))
                }
                
                step_id = tracker.start_step(agent_name, 'agent_call', input_data)
            except Exception as e:
                logger.warning(f"Failed to start agent tracking: {e}")
            
            with log_timing(logger, f"agent_call.{agent_name}", extra_fields=extra_fields):
                try:
                    result = func(self, state, *args, **kwargs)
                    
                    # End tracking with success
                    if step_id != -1:
                        try:
                            output_data = {
                                'result': result.get('result', '') if isinstance(result, dict) else str(result),
                                'agent': result.get('agent', agent_name) if isinstance(result, dict) else agent_name
                            }
                            tracker.end_step(step_id, output_data)
                        except Exception as e:
                            logger.warning(f"Failed to end agent tracking: {e}")
                    
                    logger.info(f"Agent {agent_name} executed successfully", 
                               extra={'extra_fields': {'event': 'agent_success', 'agent_name': agent_name}})
                    return result
                except Exception as e:
                    # End tracking with error
                    if step_id != -1:
                        try:
                            output_data = {'error': str(e)}
                            tracker.end_step(step_id, output_data)
                        except Exception as track_e:
                            logger.warning(f"Failed to end agent tracking on error: {track_e}")
                    
                    logger.error(f"Agent {agent_name} failed: {str(e)}", exc_info=True,
                                extra={'extra_fields': {'event': 'agent_error', 'agent_name': agent_name}})
                    raise
                except Exception as e:
                    logger.error(f"Agent {agent_name} failed: {str(e)}", exc_info=True,
                                extra={'extra_fields': {'event': 'agent_error', 'agent_name': agent_name}})
                    raise
            
        # Use the appropriate wrapper based on if the function is async or not
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def log_tool_call(logger):
    """
    Decorator for tool functions to track execution time and tool usage.
    
    Usage:
        @log_tool_call(logger)
        def my_tool_function(arg1, arg2):
            # tool implementation
    """
    def decorator(func):
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            # Get tool name
            tool_name = func.__name__
            
            # Prepare argument summary (be careful not to log sensitive data)
            arg_summary = {
                'args_count': len(args),
                'kwargs_keys': list(kwargs.keys())
            }
            
            # Extract state from args or kwargs to get context
            state = None
            if 'state' in kwargs:
                state = kwargs['state']
            
            # If state is available, extract household state from it
            if state and hasattr(state, 'get') and callable(state.get) and state.get('state'):
                household_state = state.get('state')
                context = extract_household_state_context(household_state)
                set_context(**context)
            
            # Start tracking this tool call
            current_step_id = -1
            start_time = time.time()
            
            # Prepare inputs for tracking (sanitize)
            tool_inputs = {}
            for key, value in kwargs.items():
                if key != 'state':  # Skip state object
                    if isinstance(value, (str, int, float, bool, list, dict)):
                        tool_inputs[key] = value
            
            # Log the tool call
            extra_fields = {
                'tool_name': tool_name,
                'arg_summary': arg_summary,
                'event': 'tool_execution'
            }
            
            with log_timing(logger, f"tool_call.{tool_name}", extra_fields=extra_fields):
                try:
                    result = await func(*args, **kwargs)
                    
                    # Calculate execution time
                    execution_time_ms = int((time.time() - start_time) * 1000)
                    
                    # Prepare outputs for tracking
                    tool_outputs = {'result': str(result)[:500] if result else ''}
                    
                    # Add to tracker if we have an active step
                    try:
                        from backend.utils.graph_execution_tracker import get_execution_tracker
                        tracker = get_execution_tracker()
                        tracker.add_tool_call(
                            step_id=current_step_id,
                            tool_name=tool_name,
                            inputs=tool_inputs,
                            outputs=tool_outputs,
                            success=True,
                            execution_time_ms=execution_time_ms
                        )
                    except Exception as e:
                        logger.debug(f"Failed to track tool call: {e}")
                    
                    # Log successful result summary
                    if isinstance(result, str):
                        result_summary = result[:100] + '...' if len(result) > 100 else result
                    else:
                        result_summary = str(type(result))
                        
                    logger.info(f"Tool {tool_name} executed successfully", 
                               extra={'extra_fields': {
                                   'event': 'tool_success',
                                   'tool_name': tool_name,
                                   'result_summary': result_summary,
                                   'execution_time_ms': execution_time_ms
                               }})
                    return result
                except Exception as e:
                    # Calculate execution time
                    execution_time_ms = int((time.time() - start_time) * 1000)
                    
                    # Add failed tool call to tracker
                    try:
                        from backend.utils.graph_execution_tracker import get_execution_tracker
                        tracker = get_execution_tracker()
                        tracker.add_tool_call(
                            step_id=current_step_id,
                            tool_name=tool_name,
                            inputs=tool_inputs,
                            outputs={},
                            success=False,
                            error_message=str(e),
                            execution_time_ms=execution_time_ms
                        )
                    except Exception as track_e:
                        logger.debug(f"Failed to track failed tool call: {track_e}")
                    
                    logger.error(f"Tool {tool_name} failed: {str(e)}", exc_info=True,
                                extra={'extra_fields': {
                                    'event': 'tool_error',
                                    'tool_name': tool_name,
                                    'error': str(e),
                                    'execution_time_ms': execution_time_ms
                                }})
                    raise
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            # Get tool name
            tool_name = func.__name__
            
            # Prepare argument summary (be careful not to log sensitive data)
            arg_summary = {
                'args_count': len(args),
                'kwargs_keys': list(kwargs.keys())
            }
            
            # Extract state from args or kwargs to get context
            state = None
            if 'state' in kwargs:
                state = kwargs['state']
            
            # If state is available, extract household state from it
            if state and hasattr(state, 'get') and callable(state.get) and state.get('state'):
                household_state = state.get('state')
                context = extract_household_state_context(household_state)
                set_context(**context)
            
            # Log the tool call
            extra_fields = {
                'tool_name': tool_name,
                'arg_summary': arg_summary,
                'event': 'tool_execution'
            }
            
            with log_timing(logger, f"tool_call.{tool_name}", extra_fields=extra_fields):
                try:
                    result = func(*args, **kwargs)
                    
                    # Log successful result summary
                    if isinstance(result, str):
                        result_summary = result[:100] + '...' if len(result) > 100 else result
                    else:
                        result_summary = str(type(result))
                        
                    logger.info(f"Tool {tool_name} executed successfully", 
                               extra={'extra_fields': {
                                   'event': 'tool_success',
                                   'tool_name': tool_name,
                                   'result_summary': result_summary
                               }})
                    return result
                except Exception as e:
                    logger.error(f"Tool {tool_name} failed: {str(e)}", exc_info=True,
                                extra={'extra_fields': {
                                    'event': 'tool_error',
                                    'tool_name': tool_name,
                                    'error': str(e)
                                }})
                    raise
                    
        # Use the appropriate wrapper based on if the function is async or not
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
        
    return decorator


def extract_household_state_context(state):
    """
    Extract context information from a HouseholdState object
    """
    if not state:
        return {}
        
    # Safely extract attributes
    context = {}
    
    # Try to get session_id
    if hasattr(state, 'session_id'):
        context['session_id'] = state.session_id
        
    # Try to get user_id
    if hasattr(state, 'current_app_user_id'):
        context['user_id'] = state.current_app_user_id
        
    # Try to get trace_id from uuid field
    if hasattr(state, 'uuid') and state.uuid:
        context['trace_id'] = state.uuid
        
    return context


def collect_conversations(log_dir=DEFAULT_LOG_DIR, days=1, user_id=None, 
                         session_id=None, trace_id=None, include_content=True):
    """
    Collect user queries and system answers from logs.
    
    Args:
        log_dir: Directory containing log files
        days: Number of days to look back
        user_id: Filter by specific user ID
        session_id: Filter by specific session ID
        trace_id: Filter by specific trace ID
        include_content: Whether to include full message content (can be large)
        
    Returns:
        List of conversation dictionaries with query and response pairs
    """
    import glob
    import json
    from datetime import timedelta
    import os
    
    conversations = {}
    
    # Calculate date range
    end_date = get_hanoi_now()
    start_date = end_date - timedelta(days=days)
    
    # Generate list of log files to check based on date range
    date_range = []
    current_date = start_date
    while current_date <= end_date:
        date_range.append(current_date.strftime("%Y-%m-%d"))
        current_date += timedelta(days=1)
    
    # Process each log file
    for date_str in date_range:
        # Get all log files for this date (including rollover files)
        log_pattern = os.path.join(log_dir, f"{date_str}*.log")
        log_files = glob.glob(log_pattern)
        
        for log_file in log_files:
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        try:
                            # Parse JSON log entry
                            log_entry = json.loads(line)
                            
                            # Apply filters
                            if user_id and log_entry.get('user_id') != user_id:
                                continue
                            if session_id and log_entry.get('session_id') != session_id:
                                continue
                            if trace_id and log_entry.get('trace_id') != trace_id:
                                continue
                            
                            current_trace = log_entry.get('trace_id')
                            if not current_trace:
                                continue
                                
                            # Initialize conversation for this trace if needed
                            if current_trace not in conversations:
                                conversations[current_trace] = {
                                    'trace_id': current_trace,
                                    'user_id': log_entry.get('user_id'),
                                    'session_id': log_entry.get('session_id'),
                                    'timestamp': log_entry.get('timestamp'),
                                    'query': None,
                                    'response': None
                                }
                            
                            # Check the event type to determine if it's a query or response
                            event = log_entry.get('event')
                            if not event and 'extra_fields' in log_entry:
                                event = log_entry.get('extra_fields', {}).get('event')
                                
                            # Extract user query
                            if event in ['chat_request_received', 'user_query']:
                                user_input = None
                                
                                # Try multiple possible locations where user input might be stored
                                if 'user_input' in log_entry:
                                    user_input = log_entry['user_input']
                                elif 'extra_fields' in log_entry and 'user_input' in log_entry['extra_fields']:
                                    user_input = log_entry['extra_fields']['user_input']
                                elif 'message' in log_entry and 'user query' in log_entry['message'].lower():
                                    # Extract from message field as fallback
                                    msg = log_entry['message']
                                    if ':' in msg:
                                        user_input = msg.split(':', 1)[1].strip()
                                
                                if user_input:
                                    conversations[current_trace]['query'] = user_input
                                
                            # Extract system response
                            if event in ['agent_success', 'system_response', 'chat_response_sent']:
                                response = None
                                
                                # Try multiple possible locations where response might be stored
                                if 'result' in log_entry:
                                    response = log_entry['result']
                                elif 'extra_fields' in log_entry and 'result' in log_entry['extra_fields']:
                                    response = log_entry['extra_fields']['result']
                                elif include_content and 'response' in log_entry:
                                    response = log_entry['response']
                                    
                                if response:
                                    conversations[current_trace]['response'] = response
                                    
                        except json.JSONDecodeError:
                            # Skip non-JSON lines
                            continue
                            
            except (IOError, OSError) as e:
                # Skip if file can't be read
                print(f"Error reading log file {log_file}: {str(e)}")
                continue
    
    # Filter out incomplete conversations and return as a list
    complete_conversations = [conv for conv in conversations.values() 
                             if conv['query'] is not None and conv['response'] is not None]
    
    return complete_conversations
