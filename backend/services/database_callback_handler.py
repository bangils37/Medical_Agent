"""
Database Callback Handler (Async, Write-Behind)

- Lazy DB I/O (không gọi DB trong __init__)
- Write-behind qua asyncio.Queue (batch + FIFO)
- Sampling, truncate, serialize nhanh
"""

import asyncio
import contextlib
import time
from typing import Any, Dict, List, Optional
from uuid import UUID

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.outputs import LLMResult

from backend.agents.decorators import get_registered_agents
from backend.services.database_service import (
    get_or_create_conversation,
    save_processing_step_realtime,
    update_processing_step_completion,
)
from backend.utils.enhanced_logging import get_logger

logger = get_logger(__name__)


# -----------------------------
# Helpers
# -----------------------------
def _now_ms() -> int:
    # duration: dùng monotonic để đo; khi cần lưu timestamp tuyệt đối có thể bổ sung
    return int(time.monotonic() * 1000)


def _truncate_str(s: str, limit: int) -> str:
    if not isinstance(s, str):
        return str(s)
    if len(s) <= limit:
        return s
    return f"{s[:limit]}...<+{len(s)-limit} chars>"


def _jsonify(obj: Any, str_limit: int) -> Any:
    # JSON-friendly best-effort, rẻ & an toàn
    if obj is None or isinstance(obj, (int, float, bool)):
        return obj
    if isinstance(obj, str):
        return _truncate_str(obj, str_limit)
    if isinstance(obj, (list, tuple)):
        return [_jsonify(x, str_limit) for x in obj]
    if isinstance(obj, dict):
        return {str(k): _jsonify(v, str_limit) for k, v in obj.items()}
    # best effort
    return _truncate_str(str(obj), str_limit)


async def _run_sync(func, *args, loop=None, **kwargs):
    """Chạy hàm sync trong threadpool để không block event loop."""
    loop = loop or asyncio.get_running_loop()
    return await loop.run_in_executor(None, lambda: func(*args, **kwargs))


# -----------------------------
# Handler
# -----------------------------
class DatabaseCallbackHandler(BaseCallbackHandler):
    """
    Async write-behind callback handler:
    - Events được enqueue (không block hot-path)
    - Writer tiêu thụ tuần tự, đảm bảo start -> end giữ thứ tự
    """

    # Các loại sự kiện:
    #   chain_start / chain_end / chain_error
    #   tool_start  / tool_end  / tool_error
    #   llm_start   / llm_end   / llm_error

    def __init__(
        self,
        trace_id: str,
        session_id: str,
        user_id: str,
        *,
        conversation_id: Optional[int] = None,
        sampling: float = 1.0,
        llm_payload_limit: int = 8000,
        batch_size: int = 24,
        flush_interval_s: float = 0.02,
    ):
        super().__init__()
        self.trace_id = trace_id
        self.session_id = session_id
        self.user_id = user_id
        self.conversation_id = conversation_id  # lazy resolve nếu None
        self.sampling = float(sampling)
        self.llm_payload_limit = int(llm_payload_limit)

        # Per-request tracking (trong RAM)
        self.run_id_to_step_id: Dict[UUID, int] = {}
        self.active_steps: Dict[UUID, Dict[str, Any]] = {}

        # Cache agent names 1 lần
        try:
            self._agent_names = set(get_registered_agents().keys()) | {
                "safety_detector",
                "blocked_agent",
            }
        except Exception as e:
            logger.warning("Get registered agents failed: %s", e)
            self._agent_names = {"safety_detector", "blocked_agent", "fallback_agent"}

        # Queue + writer task
        self._q: "asyncio.Queue[Dict[str, Any]]" = asyncio.Queue(maxsize=1024)
        self._writer_task = asyncio.create_task(self._writer(batch_size, flush_interval_s))
        self._closed = False

        logger.debug("DatabaseCallbackHandler initialized for trace %s", trace_id)

    # -------------------------
    # Lifecycle
    # -------------------------
    async def close(self):
        """Flush & stop writer task (gọi ở cuối request)."""
        if self._closed:
            return
        self._closed = True
        # Đẩy marker đóng
        await self._q.put({"type": "__CLOSE__"})
        with contextlib.suppress(asyncio.CancelledError):
            await self._writer_task
        logger.debug("DatabaseCallbackHandler.close() done for trace %s", self.trace_id)

    def cleanup(self):
        """Giữ API tương thích cũ; nay dùng close()."""
        pass

    # -------------------------
    # Writer
    # -------------------------
    async def _writer(self, batch_size: int, flush_interval_s: float):
        """Tiêu thụ queue và ghi DB theo batch (giữ FIFO)."""
        batch: List[Dict[str, Any]] = []
        last_flush = time.monotonic()
        loop = asyncio.get_running_loop()

        async def _flush():
            nonlocal batch, last_flush
            if not batch:
                return
            # Xử lý tuần tự để đảm bảo start -> end
            for evt in batch:
                if evt.get("type") == "__CLOSE__":
                    continue
                await self._handle_event(evt, loop=loop)
            batch.clear()
            last_flush = time.monotonic()

        try:
            while True:
                try:
                    item = await asyncio.wait_for(self._q.get(), timeout=flush_interval_s)
                    if item.get("type") == "__CLOSE__":
                        # flush phần còn lại rồi dừng
                        batch.append(item)
                        await _flush()
                        break
                    batch.append(item)
                    if len(batch) >= batch_size:
                        await _flush()
                except asyncio.TimeoutError:
                    if batch and (time.monotonic() - last_flush) >= flush_interval_s:
                        await _flush()
        except asyncio.CancelledError:
            # Best-effort flush
            with contextlib.suppress(Exception):
                await _flush()
            raise
        except Exception as e:
            logger.error("Writer loop error: %s", e, exc_info=True)

    async def _handle_event(self, evt: Dict[str, Any], loop):
        """Ghi một event xuống DB (sync services → threadpool)."""
        etype = evt["type"]

        # Lazy ensure conversation
        if self.conversation_id is None:
            try:
                self.conversation_id = await _run_sync(
                    get_or_create_conversation,
                    self.trace_id,
                    self.session_id,
                    self.user_id,
                    loop=loop,
                )
            except Exception as e:
                logger.error("get_or_create_conversation failed: %s", e, exc_info=True)

        # START events → save + set mapping
        if etype in ("chain_start", "tool_start", "llm_start"):
            try:
                step_id = await _run_sync(
                    save_processing_step_realtime,
                    self.trace_id,
                    evt["node_name"],
                    evt["step_type"],
                    evt["input_data"],
                    evt.get("parent_step_id"),
                    loop=loop,
                )
            except Exception as e:
                logger.error("save_processing_step_realtime failed: %s", e, exc_info=True)
                step_id = None

            run_id = evt["run_id"]
            # Cập nhật active/meta
            meta = self.active_steps.get(run_id, {})
            meta.update(
                {
                    "step_id": step_id,
                    "start_ms": evt["t0_ms"],
                    "step_type": evt["step_type"],
                    "name": evt["node_name"],
                    "failed_to_save": step_id is None,
                }
            )
            self.active_steps[run_id] = meta
            if step_id:
                self.run_id_to_step_id[run_id] = step_id
            return

        # END/ERROR events → update step
        if etype in ("chain_end", "chain_error", "tool_end", "tool_error", "llm_end", "llm_error"):
            run_id = evt["run_id"]
            meta = self.active_steps.get(run_id)
            if not meta:
                # Có thể do sampling / bỏ qua start / internal op — bỏ qua nhẹ nhàng
                return

            step_id = meta.get("step_id")
            failed_to_save = meta.get("failed_to_save", False)
            duration_ms = max(0, int(evt["t1_ms"] - meta.get("start_ms", evt["t1_ms"])))

            if not step_id or failed_to_save:
                # Không có DB row để update
                self.active_steps.pop(run_id, None)
                return

            try:
                ok = await _run_sync(
                    update_processing_step_completion,
                    step_id,
                    evt["output_data"],
                    duration_ms,
                    loop=loop,
                )
                if not ok:
                    logger.error("update_processing_step_completion returned False for step_id=%s", step_id)
            except Exception as e:
                logger.error("update_processing_step_completion failed: %s", e, exc_info=True)

            self.active_steps.pop(run_id, None)
            return

        # Khác → bỏ qua

    # -------------------------
    # Sampling & type detection
    # -------------------------
    def _sample_ok(self) -> bool:
        if self.sampling >= 1.0:
            return True
        # Hash rẻ từ trace_id để quyết định sampling ổn định
        try:
            h = hash(self.trace_id) & 0xFFFF
            return h < int(self.sampling * 0xFFFF)
        except Exception:
            return True

    def _determine_step_type(self, name: str, parent_run_id: Optional[UUID], serialized: Dict) -> str:
        if parent_run_id is None:
            return "graph_execution"
        if name in self._agent_names:
            return "agent_node"
        if "agent" in (name or "").lower():
            return "agent_call"
        sname = (serialized or {}).get("name", "")
        if isinstance(sname, str) and "tool" in sname.lower():
            return "tool_call"
        return "other_call"

    # -------------------------
    # Enqueue helpers
    # -------------------------
    def _enqueue(self, evt: Dict[str, Any]):
        try:
            self._q.put_nowait(evt)
        except asyncio.QueueFull:
            # Hệ thống quá tải → drop event
            logger.warning("Tracing queue overflow; dropping event: %s", evt.get("type"))

    # -------------------------
    # CHAIN/AGENT
    # -------------------------
    def on_chain_start(
        self,
        serialized: Dict[str, Any],
        inputs: Dict[str, Any],
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> None:
        if not self._sample_ok():
            return
        serialized = serialized or {}
        name = serialized.get("name", "unknown_chain")
        step_type = self._determine_step_type(name, parent_run_id, serialized)
        if step_type == "other_call":
            return

        input_data = _jsonify(inputs, self.llm_payload_limit)
        if metadata:
            input_data["metadata"] = _jsonify(metadata, self.llm_payload_limit)
        if tags:
            input_data["tags"] = list(tags)

        evt = {
            "type": "chain_start",
            "run_id": run_id,
            "parent_step_id": self.run_id_to_step_id.get(parent_run_id),
            "node_name": name,
            "step_type": step_type,
            "input_data": input_data,
            "t0_ms": _now_ms(),
        }
        # Đánh dấu local để end/error có thời điểm bắt đầu (phòng khi writer chậm)
        self.active_steps.setdefault(run_id, {"start_ms": evt["t0_ms"], "name": name, "step_type": step_type})
        self._enqueue(evt)

    def on_chain_end(self, outputs: Dict[str, Any], *, run_id: UUID, **kwargs: Any) -> None:
        if not self._sample_ok():
            return
        evt = {
            "type": "chain_end",
            "run_id": run_id,
            "output_data": _jsonify(outputs, self.llm_payload_limit),
            "t1_ms": _now_ms(),
        }
        self._enqueue(evt)

    def on_chain_error(self, error: Exception, *, run_id: UUID, **kwargs: Any) -> None:
        if not self._sample_ok():
            return
        evt = {
            "type": "chain_error",
            "run_id": run_id,
            "output_data": {
                "error": str(error),
                "error_type": type(error).__name__,
                "success": False,
            },
            "t1_ms": _now_ms(),
        }
        self._enqueue(evt)

    # -------------------------
    # TOOL
    # -------------------------
    def on_tool_start(
        self,
        serialized: Dict[str, Any],
        input_str: str,
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> None:
        if not self._sample_ok():
            return
        serialized = serialized or {}
        tool_name = serialized.get("name", "unknown_tool")
        input_data = {
            "tool_name": tool_name,
            "input": _truncate_str(input_str, self.llm_payload_limit),
        }
        if metadata:
            input_data["metadata"] = _jsonify(metadata, self.llm_payload_limit)
        if tags:
            input_data["tags"] = list(tags)

        evt = {
            "type": "tool_start",
            "run_id": run_id,
            "parent_step_id": self.run_id_to_step_id.get(parent_run_id),
            "node_name": tool_name,
            "step_type": "tool_call",
            "input_data": input_data,
            "t0_ms": _now_ms(),
        }
        self.active_steps.setdefault(run_id, {"start_ms": evt["t0_ms"], "tool_name": tool_name, "step_type": "tool_call"})
        self._enqueue(evt)

    def on_tool_end(self, output: Any, *, run_id: UUID, **kwargs: Any) -> None:
        if not self._sample_ok():
            return
        evt = {
            "type": "tool_end",
            "run_id": run_id,
            "output_data": {"output": _jsonify(output, self.llm_payload_limit), "success": True},
            "t1_ms": _now_ms(),
        }
        self._enqueue(evt)

    def on_tool_error(self, error: Exception, *, run_id: UUID, **kwargs: Any) -> None:
        if not self._sample_ok():
            return
        evt = {
            "type": "tool_error",
            "run_id": run_id,
            "output_data": {"error": str(error), "error_type": type(error).__name__, "success": False},
            "t1_ms": _now_ms(),
        }
        self._enqueue(evt)

    # -------------------------
    # LLM
    # -------------------------
    def on_llm_start(
        self,
        serialized: Dict[str, Any],
        prompts: List[str],
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> None:
        if not self._sample_ok():
            return
        serialized = serialized or {}
        model_name = serialized.get("name", "unknown_llm")
        input_data = {
            "prompts": [_truncate_str(p, self.llm_payload_limit) for p in prompts],
            "model": model_name,
            "prompt_count": len(prompts),
        }
        if metadata:
            input_data["metadata"] = _jsonify(metadata, self.llm_payload_limit)
        if tags:
            input_data["tags"] = list(tags)

        evt = {
            "type": "llm_start",
            "run_id": run_id,
            "parent_step_id": self.run_id_to_step_id.get(parent_run_id),
            "node_name": f"llm_{model_name}",
            "step_type": "llm_call",
            "input_data": input_data,
            "t0_ms": _now_ms(),
        }
        self.active_steps.setdefault(run_id, {"start_ms": evt["t0_ms"], "model_name": model_name, "step_type": "llm_call"})
        self._enqueue(evt)

    def on_llm_end(self, response: LLMResult, *, run_id: UUID, **kwargs: Any) -> None:
        if not self._sample_ok():
            return

        # Trích xuất gọn, tránh duyệt nặng
        try:
            gens = response.generations or []
            texts = [[getattr(gen, "text", "") for gen in gl] for gl in gens]
            # cắt ngắn
            texts = [[_truncate_str(t, self.llm_payload_limit) for t in gl] for gl in texts]
            llm_output = getattr(response, "llm_output", {}) or {}
            token_usage = llm_output.get("token_usage", {})
            model_name = llm_output.get("model_name", "")

            finish_reasons = []
            tool_calls = []
            for p_idx, gl in enumerate(gens):
                for g_idx, g in enumerate(gl):
                    gi = getattr(g, "generation_info", None) or {}
                    fr = gi.get("finish_reason")
                    if fr:
                        finish_reasons.append({"prompt_idx": p_idx, "gen_idx": g_idx, "finish_reason": fr})
                    msg = getattr(g, "message", None)
                    addkw = getattr(msg, "additional_kwargs", {}) if msg else {}
                    if addkw.get("tool_calls"):
                        tool_calls.append({"prompt_idx": p_idx, "gen_idx": g_idx, "tool_calls": addkw["tool_calls"]})

            output_data = {
                "response": texts,
                "token_usage": token_usage,
                "model_name": model_name,
                "finish_reasons": finish_reasons or None,
                "tool_calls": tool_calls or None,
                "success": True,
            }
        except Exception as e:
            logger.debug("LLM end extraction error: %s", e)
            output_data = {"success": True}

        evt = {
            "type": "llm_end",
            "run_id": run_id,
            "output_data": _jsonify(output_data, self.llm_payload_limit),
            "t1_ms": _now_ms(),
        }
        self._enqueue(evt)

    def on_llm_error(self, error: Exception, *, run_id: UUID, **kwargs: Any) -> None:
        if not self._sample_ok():
            return
        evt = {
            "type": "llm_error",
            "run_id": run_id,
            "output_data": {"error": str(error), "error_type": type(error).__name__, "success": False},
            "t1_ms": _now_ms(),
        }
        self._enqueue(evt)
