import asyncio
import json
from functools import lru_cache
from typing import List, Tuple, Any, Dict

from backend.services.dependencies import get_llm_service
from backend.utils.logging import get_logger
from backend.utils.task_manager import get_task_manager, TaskPriority

logger = get_logger(__name__)



# ---------- LLM clients (không lưu trạng thái) ----------
# Key phải chỉ gồm giá trị hashable và thực sự ảnh hưởng đến output
def _llm_key(main_llm: str, backup_llm: str, temperature: float, top_p: float, max_tokens: int) -> Tuple:
    return main_llm, backup_llm, float(temperature), float(top_p), int(max_tokens)

@lru_cache(maxsize=64)
def get_llm_pair_bound(main_llm: str, backup_llm: str, temperature: float, top_p: float, max_tokens: int, streaming: bool = True):
    """
    Tạo 1 client có fallbacks — cache theo hyperparams.
    Trả về client đã wrap with_fallbacks (sẵn sàng để bind tools sau này).
    """
    params = {
        "temperature": temperature, 
        "top_p": top_p, 
        "max_tokens": max_tokens,
        "streaming": streaming
    }
    svc = get_llm_service()  # bản này của bạn đã @lru_cache rồi
    primary = svc.get_client2(main_llm, **params)
    fallback = svc.get_client2(backup_llm, **params)
    return primary.with_fallbacks([fallback])

# ---------- Tools (danh sách có thể gọi) ----------
# Cache kết quả load tools theo (agent_name, version, allowed_tool_names)
@lru_cache(maxsize=256)
def get_tools_for_agent(agent_name: str, version_key: str, allowed_names: Tuple[str, ...] | None, tools_loader) -> Tuple[Any, ...]:
    """
    tools_loader: một callable (không có side-effects) để lấy danh sách tool gốc (list of Tool).
    Trả về tuple (immutable) để làm cache key ổn định.
    """
    tools: List[Any] = list(tools_loader())  # gọi đúng 1 lần
    if allowed_names is not None:
        allowed = set(allowed_names)
        tools = [t for t in tools if getattr(t, "name", None) in allowed]
    # Trả về tuple để hashable (nhưng bản thân Tool phải hashable theo id; nếu không, chỉ trả về tên)
    # An toàn nhất: map sang metadata “nhẹ” dùng lúc bind (tên) rồi lookup lại sau, nếu framework yêu cầu object thực.
    return tuple(tools)

# ---------- Abilities JSON ----------
@lru_cache(maxsize=512)
def get_abilities_json(agent_name: str, tool_names: Tuple[str, ...]) -> str:
    return json.dumps({
        "name": agent_name,
        "abilities": [f"{i+1}. {n}" for i, n in enumerate(tool_names)]
    }, ensure_ascii=False)


# ---------- Gán tools vào model (Bind) ----------
# Việc bind có thể tốn chi phí; cache theo chữ ký (model_id, tool_names, tool_choice)
def _bind_key(model_id: str, tool_names: Tuple[str, ...], tool_choice: str) -> Tuple:
    return (model_id, tool_choice, tool_names)


# Model id: cố gắng lấy một “định danh” ổn định từ client (tuỳ client của bạn)
def llm_identity(llm_client) -> str:
    # Ước lệ: lấy repr hoặc thuộc tính model/provider nếu có
    return getattr(llm_client, "model", None) or getattr(llm_client, "deployment", None) or repr(llm_client)


_bind_inflight: Dict[Tuple, asyncio.Future] = {}

@lru_cache(maxsize=256)
def _bind_tools_sync(model_id: str, tools: Tuple[Any, ...], tool_choice: str):
    # Gọi trên threadpool ở lớp ngoài nếu cần; ở đây cứ sync
    # Lưu ý: function này **không** nhận llm object trực tiếp để tránh giữ ref mạnh trong lru_cache
    raise RuntimeError("Use bind_tools_with_singleflight(...)")


async def bind_tools_with_singleflight(llm_client, tools: Tuple[Any, ...], tool_choice: str):
    """
    Single-flight + cache cho bind_tools. Trả về một "bound model" (model đã bind).
    """
    model_id = llm_identity(llm_client)
    tool_names = tuple(getattr(t, "name", repr(t)) for t in tools)
    key = _bind_key(model_id, tool_names, tool_choice)

    # 1) Thử lấy từ lru_cache (đã được build trong quá khứ)
    try:
        return _bind_tools_sync(model_id, tools, tool_choice)  # sẽ raise trước khi có cache
    except Exception:
        pass

    # 2) Single-flight
    fut = _bind_inflight.get(key)
    if fut:
        return await fut

    loop = asyncio.get_running_loop()
    fut = loop.create_future()
    _bind_inflight[key] = fut

    async def _runner():
        try:
            # Thực thi bind sync trên threadpool để không block event loop
            def _do_bind():
                if tools:
                    bound = llm_client.bind_tools(list(tools), tool_choice=tool_choice)
                else:
                    bound = llm_client.bind_tools(list(tools))
                
                # “Prime” lru_cache để lần sau trả từ cache:
                _bind_tools_sync.cache_clear()
                def _impl(mid, _tools, tc):
                    return bound
                # Monkey: re-wrap
                globals()["_bind_tools_sync"] = lru_cache(maxsize=256)(_impl)
                return bound

            bound = await loop.run_in_executor(None, _do_bind)
            fut.set_result(bound)
        except Exception as e:
            fut.set_exception(e)
        finally:
            _bind_inflight.pop(key, None)

    await get_task_manager().create_task(_runner(), priority=TaskPriority.HIGH_LOG)
    return await fut


# ---------- Tạo react agent ----------
_react_inflight: Dict[Tuple, asyncio.Future] = {}

def _react_key(name: str, model_id: str, tool_names: Tuple[str, ...], prompt_key: str | None, state_schema_id: str | None) -> Tuple:
    return (name, model_id, tool_names, prompt_key, state_schema_id)

@lru_cache(maxsize=256)
def _create_react_agent_sync(key: Tuple, factory_callable):
    # gọi factory và cache — factory phải pure theo key
    return factory_callable()

async def create_react_agent_singleflight(key: Tuple, factory_callable):
    """
    Single-flight + lru_cache cho create_react_agent. Key cần đủ phân biệt:
    (agent_name, model_id, tool_names, prompt_key, state_schema_id)
    """
    # 1) thử cache
    try:
        return _create_react_agent_sync(key, factory_callable)
    except Exception:
        pass

    # 2) single-flight
    fut = _react_inflight.get(key)
    if fut:
        return await fut

    loop = asyncio.get_running_loop()
    fut = loop.create_future()
    _react_inflight[key] = fut

    async def _runner():
        try:
            def _build():
                return _create_react_agent_sync(key, factory_callable)
            agent = await loop.run_in_executor(None, _build)
            fut.set_result(agent)
        except Exception as e:
            fut.set_exception(e)
        finally:
            await _react_inflight.pop(key, None)

    await get_task_manager().create_task(_runner(), priority=TaskPriority.HIGH_LOG)
    return await fut