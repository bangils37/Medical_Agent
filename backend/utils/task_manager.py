import asyncio
import contextlib
import itertools
import logging
from enum import IntEnum
from functools import lru_cache
from typing import Set, Coroutine, Any

logger = logging.getLogger(__name__)

class TaskPriority(IntEnum):
    # số càng nhỏ => priority càng cao
    HIGH_LOG = 1
    CRITICAL_USER_UPDATE = 2
    NORMAL_SYNC = 5
    LOW_ANALYTICS = 10


class TaskManager:
    def __init__(self, max_concurrent: int = 10, task_timeout: float | None = None):
        """
        Task manager để chạy background task an toàn.
        :param max_concurrent: số lượng task chạy đồng thời tối đa
        :param task_timeout: timeout cho từng task (None = không giới hạn)
        """
        self.tasks: Set[asyncio.Task] = set()
        self._lock = asyncio.Lock()
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self.task_timeout = task_timeout

        # Priority Queue: (priority, seq, coro)
        self._queue: "asyncio.PriorityQueue[tuple[int, int, Coroutine]]" = asyncio.PriorityQueue()
        self._shutdown = False
        self._counter = itertools.count()
        self._worker_task: asyncio.Task | None = None

    async def start(self):
        """Khởi động worker loop để xử lý queue"""
        if not self._worker_task:
            self._worker_task = asyncio.create_task(self._worker())

    async def _worker(self):
        """Worker loop lấy job từ priority queue"""
        while not self._shutdown:
            try:
                priority, seq, coro = await self._queue.get()
            except asyncio.CancelledError:
                break

            task = asyncio.create_task(self._runner(coro))
            async with self._lock:
                self.tasks.add(task)
            task.add_done_callback(self._task_done)

    async def _runner(self, coro: Coroutine):
        """Bọc coroutine với semaphore + per-task timeout + exception handling"""
        async with self._semaphore:
            try:
                if self.task_timeout:
                    return await asyncio.wait_for(coro, timeout=self.task_timeout)
                else:
                    return await coro
            except asyncio.TimeoutError:
                logger.warning(f"[TaskManager] Task timeout after {self.task_timeout}s")
            except Exception as e:
                logger.exception(f"[TaskManager] Task error: {e}")

    def _task_done(self, task: asyncio.Task):
        """Xóa task khi hoàn thành"""
        self.tasks.discard(task)

    async def create_task(self, coro: Coroutine[Any, Any, Any], priority: int = 10):
        """
        Thêm coroutine vào queue với priority.
        priority càng nhỏ → ưu tiên càng cao.
        """
        seq = next(self._counter)
        await self._queue.put((priority, seq, coro))

    async def wait_for_all(self, timeout: float):
        """
        Đợi tất cả task (bao gồm cả trong queue) hoàn thành với timeout.
        Nếu hết timeout vẫn còn task → cancel_all().
        """
        try:
            # Chờ queue rỗng
            await asyncio.wait_for(self._queue.join(), timeout=timeout)

            # Chờ các task đã tạo xong
            async with self._lock:
                tasks = list(self.tasks)

            if tasks:
                await asyncio.wait_for(asyncio.gather(*tasks, return_exceptions=True), timeout=timeout)

        except asyncio.TimeoutError:
            logger.warning(f"[TaskManager] Timeout {timeout}s reached → cancelling all tasks...")
            await self.cancel_all()

    async def cancel_all(self):
        """Hủy toàn bộ tasks còn sống và clear queue"""
        # Cancel tasks
        async with self._lock:
            tasks = list(self.tasks)
            for t in tasks:
                t.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            self.tasks.clear()

        # Clear queue
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
                self._queue.task_done()
            except asyncio.QueueEmpty:
                break

    async def shutdown(self):
        """Tắt worker và cleanup"""
        self._shutdown = True
        if self._worker_task:
            self._worker_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._worker_task
        await self.cancel_all()


@lru_cache(maxsize=1)
def get_task_manager():
    return TaskManager(10, 30)