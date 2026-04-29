"""
Version-aware chat router for the Jini AI Agent Backend.
Provides version-specific chat endpoints with different agent configurations.
"""

import asyncio
import time

from fastapi import APIRouter, HTTPException, Path

from backend.app.core.graph.builder import get_graph_async
from backend.app.dependencies import get_session_mgr
from backend.app.models import ChatRequest
from backend.app.services.chat_service import ChatService
from backend.app.services.message_processor_service import MessageProcessorService
from backend.app.services.response_service import ResponseService
from backend.app.services.state_service import build_initial_state
from backend.app.services.tracing_service import build_tracing_config
from backend.config.version_loader import (
    load_version_config_async, 
    get_available_versions_async
)
from backend.utils.enhanced_logging import (
    get_logger, set_context, log_timing,
    push_operation,
    pop_operation, generate_trace_id
)
from backend.utils.graph_execution_tracker import get_execution_tracker
from backend.utils.task_manager import get_task_manager

logger = get_logger(__name__)

router = APIRouter()

# Import centralized version/chat-type utilities
from backend.app.services.version_service import (
    validate_version_async,
    validate_chat_type,
    VALID_CHAT_TYPES,
    CHAT_TYPE_FORMAT_MAPPING,
)


@router.post("/api/{version}/chat/{chat_type}")
async def versioned_chat_endpoint(
    chat_request: ChatRequest,
    version: str = Path(..., description="API version (demo, v1, dev)"),
    chat_type: str = Path(..., description="Chat type (text, voice)")
):
    """
    Version-aware chat endpoint with different agent configurations.

    Args:
        chat_request: The chat request payload
        version: API version - determines which agents are available
        chat_type: Type of chat interaction (text=ui/html, voice=voice/vocalscript)

    Returns:
        ChatResponse with version-appropriate agent responses formatted for chat_type
    """
    # Validate inputs and load configuration
    with log_timing(logger, "request_validation_and_config", extra_fields={'event': 'request_validation'}):
        version = await validate_version_async(version)
        chat_type = validate_chat_type(chat_type)

        # Load version configuration
        version_config = await load_version_config_async(version)
        format_config = CHAT_TYPE_FORMAT_MAPPING[chat_type]

    # Start timing the entire request processing
    start_time = time.time()

    # Generate or use provided trace ID for this conversation
    request_uuid = chat_request.trace_id if hasattr(chat_request, 'trace_id') and chat_request.trace_id else generate_trace_id()

    # Set up context with trace ID and user information
    set_context(
        trace_id=request_uuid, 
        user_id=chat_request.app_user_id, 
        session_id=chat_request.session_id,
        version=version,
        chat_type=chat_type
    )

    # Push the chat request operation to the operation stack
    push_operation("versioned_chat_request")

    try:
        # Log request details with version and format info
        logger.info(f"Processing versioned chat request", extra={
            'extra_fields': {
                'event': 'versioned_chat_request_start',
                'version': version,
                'chat_type': chat_type,
                'format_config': format_config,
                'user_id': chat_request.app_user_id,
                'session_id': chat_request.session_id,
                'content_type': chat_request.content_type,
                'message_length': len(str(chat_request.messages[-1].content)) if chat_request.messages else 0,
                'enabled_agents': version_config.agents,
                'features': version_config.features
            }
        })

        # Check version-specific limits
        max_message_length = version_config.get_limit('max_conversation_length', 1000)
        if chat_request.messages and len(str(chat_request.messages[-1].content)) > max_message_length:
            raise HTTPException(
                status_code=400, 
                detail=f"Message too long for version {version}. Max length: {max_message_length}"
            )

        # === MESSAGE VALIDATION ===
        with log_timing(logger, "message_validation", extra_fields={'event': 'message_validation'}):
            # Validate messages list immediately
            if not chat_request.messages or len(chat_request.messages) == 0:
                raise HTTPException(
                    status_code=400,
                    detail="messages list cannot be empty. Provide at least one message."
                )
            
            if chat_request.messages[-1].role != "user":
                raise HTTPException(
                    status_code=400,
                    detail="last message must have role='user'"
                )
            
            logger.info(f"Messages validated successfully", extra={
                'extra_fields': {
                    'event': 'messages_validated',
                    'message_count': len(chat_request.messages),
                    'current_role': chat_request.messages[-1].role
                }
            })

        # === SESSION MANAGEMENT (from chat.py) ===
        with log_timing(logger, "session_management", extra_fields={'event': 'session_management', 'session_id': chat_request.session_id}):
            session = get_session_mgr().get_session(chat_request.session_id)
            current_app_user_id = chat_request.app_user_id or int(session.get("current_member"))
            session["current_member"] = current_app_user_id
            
            # Initialize messages list in session if not present
            if "messages" not in session:
                session["messages"] = []

        # === MESSAGE PROCESSING (Service) ===
        with log_timing(logger, "message_processing", extra_fields={'event': 'message_processing', 'message_type': chat_request.content_type}):
            # Process only the current message (last one in unified messages list)
            processed_content_list = await MessageProcessorService.process_message(
                chat_request.messages[-1],
                chat_request,
                logger
            )

            if not processed_content_list:
                logger.error("Could not process user message content.")
                raise HTTPException(
                    status_code=400,
                    detail="Failed to process message content"
                )

        # === INITIALIZE STATE (Service) ===
        with log_timing(logger, "initialize_state", extra_fields={'event': 'state_initialization'}):
            init_state = build_initial_state(
                messages=chat_request.messages,
                chat_request=chat_request,
                current_app_user_id=current_app_user_id,
                medical_id=chat_request.medical_id,
                request_uuid=request_uuid,
                version=version,
                chat_type=chat_type,
            )

            logger.debug("Initialized HouseholdState", extra={
                'extra_fields': {
                    'event': 'state_initialized',
                    'user_input_length': len(init_state.user_input) if init_state.user_input else 0,
                    'messages_count': len(init_state.messages) if hasattr(init_state, 'messages') else 0,
                    'has_location': bool(init_state.lat and init_state.lon),
                    'chat_type': chat_type,
                    'format_config': format_config
                }
            })

        # === GET CONFIGURED GRAPH ===
        with log_timing(logger, "load_graph", extra_fields={'event': 'graph_loading', 'version': version, 'chat_type': chat_type}):
            graph = await get_graph_async(version, chat_type)

        # === SETUP TRACING (Service) ===
        with log_timing(logger, "setup_tracing", extra_fields={'event': 'tracing_setup'}):
            config, db_handler, _ = build_tracing_config(
                graph=graph,
                init_state=init_state,
                version_config=version_config,
                request_uuid=request_uuid,
            )

        # === GRAPH EXECUTION ===
        tracker = get_execution_tracker()

        with tracker.track_trace(request_uuid):
            # Build safe excerpt for logging regardless of input type
            try:
                if isinstance(init_state.user_input, str):
                    user_input_excerpt = init_state.user_input[:100] + ('...' if len(init_state.user_input) > 100 else '')
                elif isinstance(init_state.user_input, list):
                    parts = []
                    for it in init_state.user_input:
                        if isinstance(it, dict):
                            t = it.get('type')
                            if t == 'text' and it.get('text'):
                                parts.append(it['text'])
                            elif t == 'image_url':
                                parts.append('[image]')
                            elif t == 'audio' or it.get('audio_data'):
                                parts.append('[audio]')
                    s = ' '.join(parts).strip()
                    user_input_excerpt = s[:100] + ('...' if len(s) > 100 else '')
                else:
                    user_input_excerpt = str(init_state.user_input)[:100]
            except Exception:
                user_input_excerpt = '[unavailable]'
                
            logger.info("Starting graph execution", extra={
                'extra_fields': {
                    'event': 'graph_execution_start',
                    'trace_id': request_uuid,
                    'user_input': user_input_excerpt,
                    'session_id': init_state.session_id,
                    'user_id': init_state.current_app_user_id,
                    'chat_type': chat_type,
                    'version': version,
                    'timestamp': time.time()
                }
            })

            push_operation("graph_execution")
            
            try:
                if chat_request.stream:
                    # === STREAMING RESPONSE (Service) ===
                    with log_timing(logger, "streaming_response_execution", extra_fields={'event': 'streaming_execution', 'version': version, 'chat_type': chat_type}):
                        return ResponseService.build_streaming_response(
                            graph=graph,
                            init_state=init_state,
                            config=config,
                            logger=logger,
                            request_uuid=request_uuid,
                            chat_request=chat_request,
                            session=session,
                            current_app_user_id=current_app_user_id,
                            async_save_history_and_update=ChatService.async_save_history_and_update,
                            async_save_conversation=ChatService.async_save_conversation,
                            chat_type=chat_type,
                            version_config=version_config,
                            extra_headers={
                                "X-Version": version,
                                "X-Chat-Type": chat_type
                            }
                        )
                else:
                    # === NON-STREAMING RESPONSE ===
                    with log_timing(logger, "non_streaming_response_execution", extra_fields={'event': 'non_streaming_execution', 'version': version, 'chat_type': chat_type}):
                        try:
                            # Get timeout from version config
                            timeout = version_config.get_limit('timeout_seconds', 30)
        
                            # Use ResponseService to build non-streaming response
                            return await ResponseService.build_non_streaming_response(
                                graph=graph,
                                init_state=init_state,
                                config=config,
                                logger=logger,
                                request_uuid=request_uuid,
                                chat_request=chat_request,
                                session=session,
                                current_app_user_id=current_app_user_id,
                                async_save_history_and_update=ChatService.async_save_history_and_update,
                                async_save_conversation=ChatService.async_save_conversation,
                                chat_type=chat_type,
                                timeout=timeout,
                                format_config=format_config,
                                start_time=start_time,
                                version_config=version_config,
                                version=version,
                            )
        
                        except asyncio.TimeoutError:
                            logger.error(f"Graph execution timed out after {timeout}s for version {version}")
                            raise HTTPException(
                                status_code=408, 
                                detail=f"Request timeout for version {version} (limit: {timeout}s)"
                            )
                        except Exception as e:
                            logger.error(f"Graph execution error: {e}", exc_info=True)
                            if version_config.is_feature_enabled('detailed_errors'):
                                error_detail = f"Graph execution error in {version}: {str(e)}"
                            else:
                                error_detail = "An error occurred processing your request"
                            raise HTTPException(status_code=500, detail=error_detail)
            finally:
                # Clean up tracking data after processing
                with log_timing(logger, "cleanup_operations", extra_fields={'event': 'cleanup', 'trace_id': request_uuid}):
                    tracker.clear_trace(request_uuid)
            
                    # Cleanup database handler in background
                    await get_task_manager().create_task(ChatService.async_cleanup_db_handler(db_handler, request_uuid))

    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise
    except Exception as e:
        logger.error(f"Unexpected error in versioned chat endpoint: {e}", exc_info=True)

        # Return version-appropriate error message
        if version_config.is_feature_enabled('detailed_errors'):
            error_detail = f"Error in {version} chat: {str(e)}"
        else:
            error_detail = "An error occurred processing your request"

        raise HTTPException(status_code=500, detail=error_detail)

    finally:
        pop_operation()





@router.get("/api/versions")
async def get_api_versions():
    """Get list of available API versions and their configurations."""
    try:
        versions = await get_available_versions_async()
        version_info = {}

        for version in versions:
            config = await load_version_config_async(version)
            version_info[version] = {
                "description": config.description,
                "agents": config.agents,
                "features": config.features,
                "limits": config.limits
            }

        return {
            "available_versions": versions,
            "version_details": version_info,
            "valid_chat_types": VALID_CHAT_TYPES,
            "chat_type_formats": {
                "text": "UI format with HTML output",
                "voice": "Voice format with VocalScript output"
            }
        }
    except Exception as e:
        logger.error(f"Failed to get version information: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve version information")


@router.get("/api/{version}/info")
async def get_version_info(version: str = Path(..., description="API version to get info for")):
    """Get detailed information about a specific API version."""
    try:
        # Validate version
        available_versions = await get_available_versions_async()
        if version not in available_versions:
            raise HTTPException(
                status_code=404, 
                detail=f"Version '{version}' not found. Available versions: {available_versions}"
            )

        config = await load_version_config_async(version)

        return {
            "version": version,
            "description": config.description,
            "agents": config.agents,
            "features": config.features,
            "limits": config.limits,
            "services": config.services,
            "valid_chat_types": VALID_CHAT_TYPES,
            "chat_type_details": CHAT_TYPE_FORMAT_MAPPING,
            "endpoints": [
                f"/api/{version}/chat/text",
                f"/api/{version}/chat/voice"
            ],
            "streaming_endpoints": [
                f"/api/{version}/chat/text?stream=true",
                f"/api/{version}/chat/voice?stream=true"
            ]
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get version info: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve version information")

