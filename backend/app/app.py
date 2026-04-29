import asyncio
import os

from backend.agents.decorators import get_registered_agents
from backend.app.services.version_service import preload_graph
from backend.config.constants import CHAT_HISTORY_FILE
from backend.config.version_loader import get_version_loader, get_available_versions
from backend.services.dependencies import get_prompt_service, get_llm_service
from backend.utils.enhanced_logging import setup_enhanced_logging, get_logger
from backend.utils.task_manager import get_task_manager

setup_enhanced_logging()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from backend.app.routers import session, chat, versioned_chat
from backend.utils.data_mapper import save_data
from backend.app.middleware.auth import BasicAuthMiddleware
from backend.app.middleware.tracing import RequestTracingMiddleware
from backend.services.database_service import init_db

from backend.app.dependencies import get_chat_history, get_session_mgr, get_medical_workflow_service
from backend.services.sync import sync_data_from_api

logger = get_logger(__name__)

from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Quản lý vòng đời ứng dụng (Lifespan management)"""
    # --- STARTUP ---
    setup_enhanced_logging()
    logger.info("Starting Medical-Workflow-Service API server (Tool Calling, API Integration)")

    # Initialize the database
    await asyncio.to_thread(init_db)

    try:
        await get_task_manager().start()
        logger.info("Task manager started successfully.")
    except Exception as e:
        logger.error(f"Error initializing task manager: {e}")
        logger.info("Starting without task manager.")

    # Preload version loader for versioned_chat.py
    try:
        version_loader = await asyncio.to_thread(get_version_loader)
        available_versions = version_loader.get_available_versions()
        logger.info(f"Preloaded version loader with {len(available_versions)} available versions: {', '.join(available_versions)}")
        await preload_graph(available_versions)
    except Exception as e:
        logger.error(f"Error initializing version loader: {e}")
        logger.info("Starting without version loader preload.")

    try:
        # Sync data from API to local storage
        # await sync_data_from_api()
        logger.info("Data sync disabled (forced local mode).")
    except Exception as e:
        logger.error(f"Initialization error: {e}")
        logger.info("Starting with empty data.")

    try:
        get_task_manager()
        get_prompt_service()
        get_llm_service()
        get_available_versions()
        get_version_loader()
        get_chat_history()
        get_session_mgr()
        get_medical_workflow_service()
        get_registered_agents()
        logger.info("All dependency services initialized successfully.")
    except Exception as e:
        logger.error(f"Error initializing dependency services: {e}")
        logger.info("Starting with empty dependency services.")

    yield
    
    # --- SHUTDOWN ---
    logger.info("Shutting down Medical-Workflow-Service API server...")
    await get_task_manager().wait_for_all(30)
    await get_task_manager().shutdown()
    await asyncio.to_thread(save_data, CHAT_HISTORY_FILE, get_chat_history())
    await asyncio.to_thread(get_session_mgr().save)
    logger.info("Local data saved. Server shutdown complete.")

app = FastAPI(title="Medical-Workflow-Service (Tool Calling)",
              description="API cho Medical Workflow Service thông minh với khả năng xử lý text, hình ảnh, âm thanh và sử dụng Tool Calling.",
              version="1.2.0",
              lifespan=lifespan)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Trong production nên giới hạn origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Tracing middleware (add first to capture all requests)
app.add_middleware(RequestTracingMiddleware)

app.include_router(chat.router)
app.include_router(versioned_chat.router)  # New version-aware chat API
app.include_router(session.router)

@app.get("/")
async def root():
    return {
        "name": "Medical-Workflow-Service API", "version": "2.0",
        "description": "API cho ứng dụng Medical-Workflow-Service thông minh",
        "endpoints": ["/chat", "/chat/stream", "/suggested_questions", "/search", "/session", "/analyze_image", "/chat_history/{app_user_id}"]
    }

@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring and load balancers."""
    return {"status": "healthy"}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Medical-Workflow-Service API")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="Host IP")
    parser.add_argument("--port", type=int, default=8000, help="Port")
    parser.add_argument("--reload", action="store_true", help="Auto reload server on code changes")
    args = parser.parse_args()

    log_level = "debug" if args.reload else "info"

    logger.info(f"Starting Medical-Workflow-Service API at http://{args.host}:{args.port}")

    # Ensure paths are absolute for better matching on Windows
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    exclude_paths = [
        "**/*.log", "**/logs/**", "**/data/**", "**/venv/**", "**/.git/**", "**/__pycache__/**", 
        "**/*.db", "**/*.json", "**/temp_files/**", "**/scratch/**", "**/.pytest_cache/**"
    ]

    uvicorn.run(
        "backend.app.app:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        reload_dirs=[os.path.join(project_root, "backend")],
        reload_excludes=exclude_paths,
        workers=1,
        log_config=None
    )


