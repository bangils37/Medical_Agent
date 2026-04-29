import asyncio
import logging
from typing import Dict, Any, Tuple

from langgraph.graph import StateGraph, START
from langgraph.graph.state import CompiledStateGraph

import backend.agents # Triggers auto-registration of all agents
from backend.agents.decorators import get_registered_agents
from backend.app.core.state import HouseholdState
from backend.config.version_loader import load_version_config
from backend.utils.enhanced_logging import get_logger, log_timing
from backend.utils.task_manager import get_task_manager, TaskPriority

logger = get_logger(__name__)

# Cache cho các đồ thị đã biên dịch
_graph_cache: Dict[Tuple[str, str], CompiledStateGraph] = {}
_inflight: Dict[Tuple[str, str], asyncio.Future] = {}

async def _build_graph_async(version: str = "v1", chat_type: str = "text") -> CompiledStateGraph:
    """
    Xây dựng và biên dịch đồ thị một cách bất đồng bộ.
    Hiện tại đã được rút gọn để chỉ chạy duy nhất medical_agent.
    """
    # Load version-specific configuration
    with log_timing(logger, "load_version_config", extra_fields={
        'event': 'version_config_loading',
        'version': version,
        'chat_type': chat_type
    }):
        version_config = load_version_config(version)

    if logger.isEnabledFor(logging.INFO):
        logger.info("Building single-agent graph (medical_agent) for version=%s, chat_type=%s", version, chat_type)

    # Determine format based on chat_type
    if chat_type == "voice":
        format_config = {
            'output_format_type': 'vocalscript',
            'present_format_type': 'voice',
            "lang_format_type": "vi"
        }
    else:  # Default to text/html
        format_config = {
            'output_format_type': 'html',
            'present_format_type': 'ui',
            "lang_format_type": "vi"
        }

    graph = StateGraph(HouseholdState)

    # Khởi tạo medical_agent trực tiếp từ registry
    all_agents = get_registered_agents()
    medical_cls = all_agents.get("medical_agent")
    
    if not medical_cls:
        raise RuntimeError("medical_agent not found in registry. Check backend/agents/medical_agent/agent.py")

    # Khởi tạo medical_agent instance
    inst = medical_cls(
        "medical_agent", 
        version_config=version_config
    )
    inst.output_format_type = format_config['output_format_type']
    inst.present_format_type = format_config['present_format_type']
    inst.lang_format_type = format_config['lang_format_type']

    # Thêm medical_agent vào graph như một subgraph để hỗ trợ streaming
    runnable = await inst.get_runnable()
    graph.add_node("medical_agent", runnable)
    
    # Luồng trực tiếp duy nhất: START -> medical_agent -> END
    graph.add_edge(START, "medical_agent")
    from langgraph.graph import END
    graph.add_edge("medical_agent", END)
    
    if logger.isEnabledFor(logging.INFO):
        logger.info("Graph flow established: START -> medical_agent -> END")

    # Biên dịch đồ thị
    with log_timing(logger, "graph_compilation", extra_fields={'event': 'graph_compilation', 'version': version}):
        return graph.compile()

async def get_graph_async(version: str = "v1", chat_type: str = "text") -> CompiledStateGraph:
    """
    Main API for getting the compiled graph with caching and single-flight.
    """
    key = (version, chat_type)

    # 1) Check cache
    if key in _graph_cache:
        return _graph_cache[key]

    # 2) Handle concurrent requests (single-flight)
    if key in _inflight:
        return await _inflight[key]

    loop = asyncio.get_running_loop()
    fut = loop.create_future()
    _inflight[key] = fut

    async def _runner():
        try:
            compiled = await _build_graph_async(version, chat_type)
            _graph_cache[key] = compiled
            fut.set_result(compiled)
        except Exception as e:
            logger.error(f"Failed to build graph for {key}: {e}", exc_info=True)
            fut.set_exception(e)
        finally:
            _inflight.pop(key, None)

    # Chạy việc xây dựng đồ thị trong task nền
    await get_task_manager().create_task(_runner(), priority=TaskPriority.HIGH_LOG)
    return await fut

def get_graph(version: str = "v1", chat_type: str = "text") -> CompiledStateGraph:
    """Wrapper đồng bộ (không khuyến khích sử dụng trong ngữ cảnh async)."""
    key = (version, chat_type)
    if key in _graph_cache:
        return _graph_cache[key]
        
    loop = asyncio.get_event_loop()
    if loop.is_running():
        # This is bad, but if we're in a running loop we should have used get_graph_async
        # For safety, we try to run it but it might fail
        return asyncio.run_coroutine_threadsafe(get_graph_async(version, chat_type), loop).result()
    return loop.run_until_complete(get_graph_async(version, chat_type))