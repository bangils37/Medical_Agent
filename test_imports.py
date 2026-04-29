
import sys
import os

print("Adding workspace root to sys.path...")
sys.stdout.flush()
workspace_root = r"d:\A-Long-Time\retrieval-service"
if workspace_root not in sys.path:
    sys.path.append(workspace_root)

print("Testing imports...")
sys.stdout.flush()
print("Step 1: Importing config module...")
sys.stdout.flush()
try:
    from retrieval_service.src.app import config
    print("Config module imported.")
    sys.stdout.flush()
    settings = config.get_settings()
    print("Settings object obtained.")
    sys.stdout.flush()
    print(f"App Name: {settings.APP_NAME}")
    sys.stdout.flush()
except Exception as e:
    print(f"Error in Step 1: {e}")
    sys.stdout.flush()
    import traceback
    traceback.print_exc()
    sys.stderr.flush()

print("Step 2: Importing Qdrant client...")
sys.stdout.flush()
try:
    from retrieval_service.src.app.clients.qdrant_client import QdrantDB
    print("Qdrant client imported.")
    sys.stdout.flush()
except Exception as e:
    print(f"Error in Step 2: {e}")
    sys.stdout.flush()

print("Step 3: Importing OpenAI client...")
sys.stdout.flush()
try:
    from retrieval_service.src.app.clients.openai_client import OpenAIEmbeddingClient
    print("OpenAI client imported.")
    sys.stdout.flush()
except Exception as e:
    print(f"Error in Step 3: {e}")
    sys.stdout.flush()

print("Step 4: Importing SearchService...")
sys.stdout.flush()
try:
    from retrieval_service.src.app.services.search_service import SearchService
    print("SearchService imported.")
    sys.stdout.flush()
except Exception as e:
    print(f"Error in Step 4: {e}")
    sys.stdout.flush()

print("All tests completed.")
sys.stdout.flush()


