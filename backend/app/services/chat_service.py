from typing import Any, Dict, List, Optional

from backend.app.dependencies import get_session_mgr, save_chat_history
from backend.services.database_service import save_conversation
from backend.utils.enhanced_logging import get_logger, set_context, log_timing

logger = get_logger(__name__)


class ChatService:
    """
    Business logic helpers for chat: persistence of history, conversations, and cleanup.
    Extracted from routers.chat to follow MVC separation.
    """

    @staticmethod
    async def async_save_history_and_update(
        current_app_user_id: Optional[str],
        messages: List[Dict[str, Any]],
        session_id: str,
        trace_id: Optional[str] = None,
    ) -> None:
        """
        Save chat history and update session with trace context.
        """
        # Set trace context if provided
        if trace_id:
            set_context(trace_id=trace_id, user_id=current_app_user_id, session_id=session_id)

        # Use operation timing for history saving
        with log_timing(
            logger,
            "save_history",
            extra_fields={
                'event': 'history_saving',
                'session_id': session_id,
                'message_count': len(messages) if messages else 0,
            },
        ):
            if current_app_user_id:
                summary = ""  # Placeholder for future LLM-generated summary

                # Save chat history
                save_chat_history(
                    current_app_user_id,
                    messages,
                    summary,
                    session_id,
                )

                logger.debug(
                    f"Chat history saved for user {current_app_user_id}",
                    extra={
                        'extra_fields': {
                            'event': 'history_saved',
                            'user_id': current_app_user_id,
                            'session_id': session_id,
                        }
                    },
                )

            # Update session
            get_session_mgr().update_session(
                session_id,
                {"messages": messages},
            )

            logger.debug(
                f"Session {session_id} updated",
                extra={
                    'extra_fields': {
                        'event': 'session_updated',
                        'session_id': session_id,
                    }
                },
            )

    @staticmethod
    async def async_save_conversation(
        *,
        trace_id: str,
        session_id: str,
        user_id: Optional[str],
        messages: List[Dict[str, Any]],
        system_answer: str,
        intent_classification: Optional[str] = None,
    ) -> None:
        """
        Persist conversation summary with extracted user query.
        """
        try:
            # Set context for logging
            set_context(trace_id=trace_id, user_id=user_id, session_id=session_id)

            logger.debug(
                "Starting conversation save",
                extra={
                    'extra_fields': {
                        'event': 'conversation_save_start',
                        'trace_id': trace_id,
                        'session_id': session_id,
                    }
                },
            )

            # Extract user query from messages
            user_messages = [msg for msg in messages if msg.get("role") == "user"]
            user_query = ""
            if user_messages:
                last_user_msg = user_messages[-1]
                if isinstance(last_user_msg.get("content"), list):
                    for content_item in last_user_msg["content"]:
                        if content_item.get("type") == "text":
                            user_query += content_item.get("text", "")
                else:
                    user_query = last_user_msg.get("content", "")

            # Execute database save
            save_conversation(
                trace_id=trace_id,
                session_id=session_id,
                user_id=user_id,
                user_query=user_query,
                system_answer=system_answer,
                intent_classification=intent_classification,
            )

            logger.debug(
                "Conversation saved successfully",
                extra={
                    'extra_fields': {
                        'event': 'conversation_saved',
                        'trace_id': trace_id,
                        'user_query_length': len(user_query),
                        'system_answer_length': len(system_answer),
                    }
                },
            )
        except Exception as e:
            logger.error(
                f"Failed to save conversation: {e}",
                exc_info=True,
                extra={
                    'extra_fields': {
                        'event': 'conversation_save_error',
                        'trace_id': trace_id,
                        'error': str(e),
                    }
                },
            )

    @staticmethod
    async def async_cleanup_db_handler(db_handler, trace_id: Optional[str] = None) -> None:
        """
        Cleanup database handler resources.
        """
        try:
            if trace_id:
                set_context(trace_id=trace_id)

            logger.debug(
                "Starting database handler cleanup",
                extra={
                    'extra_fields': {
                        'event': 'db_handler_cleanup_start',
                        'trace_id': trace_id or 'unknown',
                    }
                },
            )

            if db_handler:
                db_handler.cleanup()

            logger.debug(
                "Database handler cleanup completed",
                extra={
                    'extra_fields': {
                        'event': 'db_handler_cleanup_success',
                        'trace_id': trace_id or 'unknown',
                    }
                },
            )
        except Exception as e:
            logger.error(
                f"Error during database handler cleanup: {e}",
                exc_info=True,
                extra={
                    'extra_fields': {
                        'event': 'db_handler_cleanup_error',
                        'trace_id': trace_id or 'unknown',
                        'error': str(e),
                    }
                },
            )
        finally:
            if db_handler:
                await db_handler.close()
