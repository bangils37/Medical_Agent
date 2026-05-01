
import asyncio
import os
import platform
import time

# Import fcntl only on Unix-like systems
if platform.system() != 'Windows':
    import fcntl

from backend.utils.enhanced_logging import get_logger
from backend.config.constants import get_data_dir
from backend.app.dependencies import get_medical_workflow_service

logger = get_logger(__name__)

async def _sync_with_server():
    """
    Perform the actual data synchronization with the server.
    """
    logger.info("Syncing data from API to local storage...")
    medical_workflow_service = get_medical_workflow_service()
    sync_result = await medical_workflow_service.force_sync_with_server()

    if sync_result:
        logger.info("Successfully synced data from API to local storage")
    else:
        logger.warning("Failed to sync data from API to local storage")

    return sync_result


async def _sync_windows(lock_file_path):
    """
    Windows-specific implementation of data synchronization with file locking.
    Uses a simple file existence check as a basic lock mechanism.
    """
    lock_acquired = False
    temp_lock_path = f"{lock_file_path}.tmp"

    try:
        # Read the last sync time
        def _read_last_sync():
            if not os.path.exists(lock_file_path):
                return 0.0
            with open(lock_file_path, 'r') as lock_file:
                return float(lock_file.read().strip() or '0')
        
        last_sync_time = await asyncio.to_thread(_read_last_sync)
        current_time = time.time()

        # Only sync if it's been more than 5 minutes since the last sync
        if current_time - last_sync_time > 300:  # 5 minutes in seconds
            # Try to create a temporary lock file
            def _try_lock():
                if not os.path.exists(temp_lock_path):
                    with open(temp_lock_path, 'w') as f:
                        f.write(str(current_time))
                    return True
                return False
            
            lock_acquired = await asyncio.to_thread(_try_lock)
            
            if lock_acquired:
                # Perform the sync
                sync_result = await _sync_with_server()

                # Update the last sync time
                def _update_sync_time():
                    with open(lock_file_path, 'w') as lock_file:
                        lock_file.write(str(current_time))
                    if os.path.exists(temp_lock_path):
                        os.remove(temp_lock_path)
                
                await asyncio.to_thread(_update_sync_time)
                return sync_result
            else:
                logger.info("Another worker is currently syncing data, skipping sync")
        else:
            logger.info(f"Skipping sync as another worker has already synced recently ({int(current_time - last_sync_time)} seconds ago)")

    except Exception as e:
        logger.error(f"Error during Windows sync lock handling: {e}")
    finally:
        # Clean up the temporary lock file if it exists
        if lock_acquired:
            def _cleanup():
                if os.path.exists(temp_lock_path):
                    os.remove(temp_lock_path)
            await asyncio.to_thread(_cleanup)

    return False


async def _sync_linux(lock_file_path):
    """
    Linux/Unix-specific implementation of data synchronization with file locking.
    Uses fcntl for proper file locking.
    """
    try:
        # Try to acquire the lock with a timeout
        with open(lock_file_path, 'r+') as lock_file:
            try:
                # Try to acquire the lock with a timeout (non-blocking)
                fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)

                # Check if another worker has already synced recently
                lock_file.seek(0)
                last_sync_time = float(lock_file.read().strip() or '0')
                current_time = time.time()

                # Only sync if it's been more than 5 minutes since the last sync
                if current_time - last_sync_time > 300:  # 5 minutes in seconds
                    # Perform the sync
                    sync_result = await _sync_with_server()

                    # Update the last sync time
                    lock_file.seek(0)
                    lock_file.write(str(current_time))
                    lock_file.truncate()

                    return sync_result
                else:
                    logger.info(f"Skipping sync as another worker has already synced recently ({int(current_time - last_sync_time)} seconds ago)")

            except IOError:
                # Another worker has the lock
                logger.info("Another worker is currently syncing data, skipping sync")
            finally:
                # Release the lock
                fcntl.flock(lock_file, fcntl.LOCK_UN)
    except Exception as e:
        logger.error(f"Error during Linux sync lock handling: {e}")

    return False


async def sync_data_from_api():
    """
    Synchronize data from API to local storage with proper locking to handle multiple workers.
    Uses different locking mechanisms for Windows and Linux/Unix platforms.
    """
    # Use a file-based lock to prevent multiple workers from syncing simultaneously
    lock_file_path = os.path.join(get_data_dir(), "sync_lock")

    try:
        # Create lock file if it doesn't exist
        def _init_lock_file():
            if not os.path.exists(lock_file_path):
                with open(lock_file_path, 'w') as f:
                    f.write('0')
        
        await asyncio.to_thread(_init_lock_file)

        # Different locking mechanisms for different platforms
        if platform.system() == 'Windows':
            return await _sync_windows(lock_file_path)
        else:
            return await _sync_linux(lock_file_path)
    except Exception as e:
        logger.error(f"Error during sync lock handling: {e}")
        return False


