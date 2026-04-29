
import sys
import os
from pathlib import Path

# Add the workspace root to sys.path
workspace_root = r"d:\A-Long-Time\retrieval-service"
if workspace_root not in sys.path:
    sys.path.append(workspace_root)

print("Step 1: Importing logging_config...")
sys.stdout.flush()
from retrieval_service.src.app.log.logging_config import setup_logging
print("Step 2: Calling setup_logging()...")
sys.stdout.flush()
setup_logging()
print("Step 3: setup_logging() finished.")
sys.stdout.flush()
