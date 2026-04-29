import asyncio
import json
import re
import time
from collections import defaultdict
from html import unescape
from typing import Any, AsyncGenerator, Dict, Optional

from starlette.responses import StreamingResponse

from backend.app.models import ChatResponse
from backend.utils.enhanced_logging import push_operation, pop_operation
from backend.utils.task_manager import TaskPriority, get_task_manager


class ResponseService:
    """
    Service chịu trách nhiệm xây dựng các phản hồi streaming và non-streaming cho chat.
    """

    @staticmethod
    def post_process(content: Any, chat_type: str) -> str:
        """Hậu xử lý nội dung phản hồi dựa trên loại chat (chat_type)."""
        if not content:
            return ""

        # Nếu content là một list (ví dụ: multimodal từ Gemini), nối các phần văn bản lại với nhau
        if isinstance(content, list):
            parts = []
            for part in content:
                if isinstance(part, str):
                    parts.append(part)
                elif isinstance(part, dict):
                    if "text" in part:
                        parts.append(part["text"])
                    elif "content" in part:
                        parts.append(part["content"])
            content = " ".join(parts)

        if not isinstance(content, str):
            content = str(content)

        if chat_type == "voice":
            if "<" in content and ">" in content:
                content = re.sub(r"<[^>]+>", "", content)
            content = unescape(content)
            content = re.sub(r"\*\*(.*?)\*\*", r"\1", content)
            content = re.sub(r"\*(.*?)\*", r"\1", content)
            content = re.sub(r"`(.*?)`", r"\1", content)
        elif chat_type == "text":
            content = unescape(content) if content else ""
        return content

    @staticmethod
    async def build_non_streaming_response(
        *,
        graph,
        init_state,
        config: Dict[str, Any],
        logger,
        request_uuid: str,
        chat_request,
        session: Dict[str, Any],
        current_app_user_id: str,
        async_save_history_and_update,
        async_save_conversation,
        chat_type: Optional[str] = None,
        timeout: int = 30,
        format_config: Optional[Dict[str, Any]] = None,
        start_time: float = None,
        version_config = None,
        version: str = None,
    ) -> ChatResponse:
        """
        Xây dựng phản hồi non-streaming bằng cách thực thi graph và xử lý kết quả.
        """
        push_operation("non_stream_response")
        response_start_time = time.time()

        try:
            # Execute with timeout
            result = await asyncio.wait_for(
                graph.ainvoke(init_state, config=config),
                timeout=timeout
            )

            # Extract result
            if hasattr(result, 'result'):
                response_content = result.result
            elif isinstance(result, dict) and 'result' in result:
                response_content = result['result']
            else:
                response_content = str(result)

            # Apply chat_type specific post-processing
            response_content = ResponseService.post_process(response_content, chat_type)

            # Update state
            init_state.result = response_content

        except asyncio.TimeoutError:
            logger.error(f"Graph execution timed out after {timeout}s")
            raise
        except Exception as e:
            logger.error(f"Graph execution error: {e}", exc_info=True)
            raise
        finally:
            pop_operation()

        # Lưu vào lịch sử session
        session["messages"].append({
            "role": "assistant",
            "content": init_state.result
        })

        # Save chat history in background
        await get_task_manager().create_task(
            async_save_history_and_update(
                current_app_user_id,
                session["messages"],
                chat_request.session_id,
                request_uuid
            ), TaskPriority.CRITICAL_USER_UPDATE
        )

        # Save conversation to database in background
        await get_task_manager().create_task(
            async_save_conversation(
                trace_id=request_uuid,
                session_id=chat_request.session_id,
                user_id=current_app_user_id,
                messages=session["messages"],
                system_answer=init_state.result,
                intent_classification=getattr(init_state, 'intent', None)
            ), TaskPriority.CRITICAL_USER_UPDATE
        )

        # Ensure we have a valid response
        if not response_content or (isinstance(response_content, str) and response_content.strip() == ""):
            response_content = "Xin lỗi, tôi không thể tạo phản hồi phù hợp. Vui lòng thử lại."

        # End timing the entire request
        total_request_time = round(time.time() - (start_time or response_start_time), 3)
        logger.info(f"Request {request_uuid} completed in {total_request_time}s", 
                extra={
                    'extra_fields': {
                        'event': 'request_complete',
                        'trace_id': request_uuid,
                        'total_duration_sec': total_request_time,
                        'chat_type': chat_type,
                        'response_length': len(response_content)
                    }
                })

        # Return the response with unified structure
        return ChatResponse(
            session_id=chat_request.session_id,
            response_text=response_content,
            response_metadata={
                "usage": {
                    "prompt_token_count": 0,  # Will be filled by token tracking
                    "candidates_token_count": 0,  # Will be filled by token tracking
                    "total_token_count": 0  # Will be filled by token tracking
                },
                "trace_id": request_uuid,
                "session_id": chat_request.session_id,
                "event_data": init_state.event_datas[-1] if init_state.event_datas and len(init_state.event_datas) > 0 else None,
                "is_command": getattr(init_state, 'is_command', False),
                "command_data": getattr(init_state, 'command_data', None)
            },
            audio_response=None,
            response_format=format_config["output_format_type"] if format_config else None,
            content_type=chat_request.content_type,
            trace_id=request_uuid,
        )

    @staticmethod
    def build_streaming_response(
        *,
        graph,
        init_state,
        config: Dict[str, Any],
        logger,
        request_uuid: str,
        chat_request,
        session: Dict[str, Any],
        current_app_user_id: str,
        async_save_history_and_update,
        async_save_conversation,
        chat_type: Optional[str] = None,
        extra_headers: Optional[Dict[str, str]] = None,
        version: str = None,
        version_config = None,
    ) -> StreamingResponse:
        """
        Tạo một StreamingResponse để stream các chunk từ graph.
        Phụ thuộc vào các helper được cung cấp để lưu lịch sử và hội thoại.
        """

        async def stream_generator() -> AsyncGenerator[str, None]:
            stream_start_time = time.time()
            chunks_sent = 0
            total_tokens = 0

            # Đưa operation streaming vào stack
            push_operation("stream_response")

            try:
                logger.info(
                    f"Starting streaming response for request {request_uuid}",
                    extra={
                        'extra_fields': {
                            'event': 'stream_started',
                            'trace_id': request_uuid,
                            'session_id': chat_request.session_id
                        }
                    }
                )

                result_chunk = defaultdict(str)
                stream_start_time = time.time()
                last_heartbeat_time = stream_start_time
                HEARTBEAT_INTERVAL = 5.0 # Seconds

                # Thêm version_config vào config của graph để các node có thể truy cập
                if version_config:
                    if "configurable" not in config:
                        config["configurable"] = {}
                    config["configurable"]["version_config"] = version_config

                # Khi sử dụng subgraphs=True và stream_mode="messages", 
                # LangGraph trả về các tuple (namespace, data)
                stream_iterator = graph.astream(
                    init_state,
                    stream_mode="messages",
                    config=config,
                    checkpoint_during=False,
                    debug=False,
                    subgraphs=True,
                )

                while True:
                    try:
                        # Đợi chunk tiếp theo với timeout ngắn để có thể gửi heartbeat
                        chunk_task = asyncio.create_task(stream_iterator.__anext__())
                        
                        while not chunk_task.done():
                            # Đợi một chút
                            await asyncio.sleep(0.5)
                            
                            # Kiểm tra xem có cần gửi heartbeat không
                            now = time.time()
                            if now - last_heartbeat_time >= HEARTBEAT_INTERVAL:
                                # Gửi SSE comment làm heartbeat để giữ kết nối
                                yield f": keep-alive {round(now - stream_start_time, 1)}s\n\n"
                                last_heartbeat_time = now
                        
                        chunk = await chunk_task
                    except StopAsyncIteration:
                        break
                    except Exception as e:
                        logger.error(f"Error getting next chunk from graph: {e}")
                        break

                    # Phân tích chunk một cách phòng vệ
                    namespace = ()
                    message = chunk
                    metadata = {}
                    
                    if isinstance(chunk, tuple):
                        if len(chunk) == 2:
                            namespace, data = chunk
                            # data thường là (message, metadata)
                            if isinstance(data, tuple) and len(data) >= 2:
                                message = data[0]
                                metadata = data[1]
                            else:
                                message = data
                        elif len(chunk) == 3:
                            # Một số phiên bản cũ trả về (namespace, message, metadata)
                            namespace, message, metadata = chunk
                    
                    node_name = metadata.get('langgraph_node', 'unknown')
                    # Log chi tiết để debug
                    logger.info(f"Stream event: node={node_name}, namespace={namespace}, type={type(message).__name__}, data_preview={str(message)[:100]}")
                    
                    # Xác định xem chunk này có thuộc về ReasoningNode hay không
                    # Chúng ta chỉ muốn stream nội dung từ ReasoningNode tới người dùng
                    # Tuy nhiên, chúng ta có thể cho phép một số "status" chunks từ các node khác
                    is_reasoning_node = node_name == "ReasoningNode"
                    
                    # Hỗ trợ thông báo trạng thái "Thinking..." nếu TTFT quá cao
                    if not is_reasoning_node:
                        # Nếu là QueryAnalysisNode và chưa có token nào được gửi, có thể gửi một tín hiệu nhỏ
                        # nhưng hiện tại ta giữ logic ẩn node nội bộ để tránh "double-output"
                        continue

                    if is_reasoning_node:
                        if chunks_sent == 0:
                            ttft_ms = round((time.time() - stream_start_time) * 1000, 2)
                            logger.info(f"TTFT (from stream start): {ttft_ms}ms", extra={'extra_fields': {'event': 'ttft', 'duration_ms': ttft_ms}})
                        
                        # Trích xuất nội dung văn bản từ message chunk
                        text = ""
                        # message có thể là AIMessageChunk, BaseMessage hoặc dict
                        content = getattr(message, "content", None) if not isinstance(message, dict) else message.get("content")
                        
                        if content:
                            if isinstance(content, str):
                                text = content
                            elif isinstance(content, list):
                                for part in content:
                                    if isinstance(part, str):
                                        text += part
                                    elif isinstance(part, dict):
                                        if "text" in part:
                                            text += part["text"]
                                        elif "thinking" in part:
                                            # Trích xuất nội dung thinking
                                            text += part["thinking"]
                        
                        if not text:
                            continue

                        # Tùy chọn chuyển đổi văn bản cho voice (loại bỏ HTML)
                        transformed = text
                        if chat_type == "voice":
                            transformed = ResponseService.post_process(transformed, chat_type)

                        # Format SSE message
                        data = {
                            "chunk": transformed,
                            "type": "html" if chat_type != "voice" else "text",
                            "content_type": chat_request.content_type
                        }

                        # Update accumulation
                        result_chunk["chunk"] += text
                        result_chunk["type"] = "html"
                        result_chunk["content_type"] = chat_request.content_type

                        # Increment counters for metrics
                        chunks_sent += 1
                        total_tokens += len(text.split())

                        # Log chunk with detailed metrics
                        logger.info(
                            f"Streaming chunk {chunks_sent} from namespace {namespace}",
                            extra={
                                'extra_fields': {
                                    'event': 'stream_chunk',
                                    'trace_id': request_uuid,
                                    'chunk_size': len(text),
                                    'chunk_number': chunks_sent,
                                    'namespace': str(namespace),
                                    'time_elapsed': round(time.time() - stream_start_time, 3)
                                }
                            }
                        )

                        yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
                        await asyncio.sleep(0)

                # Stream complete - send completion message
                completion_data = {
                    "complete": True,
                    "content_type": chat_request.content_type,
                    "event_data": init_state.event_datas[-1] if getattr(init_state, 'event_datas', None) else None,
                    "is_command": getattr(init_state, 'is_command', False),
                    "command_data": getattr(init_state, 'command_data', None),
                }

                # Log completion with metrics
                stream_duration = round(time.time() - stream_start_time, 3)
                logger.info(
                    f"Streaming complete for request {request_uuid}",
                    extra={
                        'extra_fields': {
                            'event': 'system_response',
                            'trace_id': request_uuid,
                            'duration_sec': stream_duration,
                            'chunks_sent': chunks_sent,
                            'total_tokens': total_tokens,
                            'tokens_per_second': round(total_tokens / stream_duration, 2) if stream_duration > 0 else 0,
                            'response_length': len(result_chunk["chunk"]),
                            'result': result_chunk["chunk"][:500] + '...' if len(result_chunk["chunk"]) > 500 else result_chunk["chunk"]
                        }
                    }
                )

                yield f"data: {json.dumps(completion_data, ensure_ascii=False)}\n\n"

                # Save message to session
                session["messages"].append({
                    "role": "assistant",
                    "content": result_chunk["chunk"],
                    "type": result_chunk["type"]
                })

                # Save chat history in background
                await get_task_manager().create_task(
                    async_save_history_and_update(
                        current_app_user_id,
                        session["messages"],
                        chat_request.session_id,
                        request_uuid
                    ), TaskPriority.CRITICAL_USER_UPDATE
                )

                # Save conversation to database in background
                await get_task_manager().create_task(
                    async_save_conversation(
                        trace_id=request_uuid,
                        session_id=chat_request.session_id,
                        user_id=current_app_user_id,
                        messages=session["messages"],
                        system_answer=result_chunk["chunk"],
                        intent_classification=getattr(init_state, 'intent', None)
                    ), TaskPriority.CRITICAL_USER_UPDATE
                )

            except Exception as e:
                # Log the error
                logger.error(
                    f"Stream error in request {request_uuid}: {str(e)}",
                    exc_info=True,
                    extra={
                        'extra_fields': {
                            'event': 'stream_error',
                            'trace_id': request_uuid,
                            'error': str(e)
                        }
                    }
                )

                # Send error message
                error_data = {
                    "error": str(e),
                    "type": "error"
                }
                yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"
            finally:
                # Pop streaming operation from stack
                pop_operation()

            yield "data: [DONE]\n\n"

        headers = {
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Content-Type": "text/event-stream",
            "X-Accel-Buffering": "no"
        }
        if extra_headers:
            headers.update(extra_headers)

        return StreamingResponse(
            stream_generator(),
            media_type="text/event-stream",
            headers=headers
        )
