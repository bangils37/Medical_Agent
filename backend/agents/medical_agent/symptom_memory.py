import asyncio
import json
import os
from typing import List, Dict
from backend.config.constants import SYMPTOM_MEMORY_CACHE_DIR


class SymptomMemory:
    """Singleton class quản lý lịch sử hội thoại và lưu cache ra file JSON."""

    _instance = None  # Singleton instance

    def __new__(cls, *args, **kwargs):
        """Đảm bảo chỉ tạo duy nhất một instance (Singleton)."""
        if cls._instance is None:
            cls._instance = super(SymptomMemory, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        """Khởi tạo SymptomMemory, load dữ liệu từ file cache nếu có."""
        if self._initialized:   # đảm bảo init chỉ chạy 1 lần
            return
        self.history: List[Dict[str, str]] = []
        self.load_from_file()
        self._initialized = True

    def add_message(self, role: str, content: str):
        """Thêm một tin nhắn vào lịch sử hội thoại.

        Args:
            role (str): Vai trò của tin nhắn, chỉ nhận giá trị "human" hoặc "ai".
            content (str): Nội dung tin nhắn.

        Raises:
            ValueError: Nếu role không phải "human" hoặc "ai".
        """
        if role not in ["human", "ai"]:
            raise ValueError("role phải là 'human' hoặc 'ai'")
        self.history.append({"role": role, "content": content})

    def edit_message(self, index: int, new_content: str):
        """Sửa nội dung của một tin nhắn trong lịch sử.

        Args:
            index (int): Vị trí của tin nhắn trong lịch sử.
            new_content (str): Nội dung mới để thay thế.

        Raises:
            IndexError: Nếu index không hợp lệ.
        """
        if 0 <= index < len(self.history):
            self.history[index]["content"] = new_content
        else:
            raise IndexError("Index không tồn tại trong lịch sử chat")

    def delete_message(self, index: int):
        """Xoá một tin nhắn khỏi lịch sử.

        Args:
            index (int): Vị trí của tin nhắn cần xoá.

        Raises:
            IndexError: Nếu index không hợp lệ.
        """
        if 0 <= index < len(self.history):
            self.history.pop(index)
        else:
            raise IndexError("Index không tồn tại trong lịch sử chat")

    def clear_history(self):
        """Xoá toàn bộ lịch sử hội thoại và file cache."""
        self.history = []
        if os.path.exists(SYMPTOM_MEMORY_CACHE_DIR):
            os.remove(SYMPTOM_MEMORY_CACHE_DIR)

    def get_history(self) -> List[Dict[str, str]]:
        """Lấy toàn bộ lịch sử hội thoại hiện tại.

        Returns:
            List[Dict[str, str]]: Danh sách tin nhắn, mỗi tin nhắn có dạng:
                {
                    "role": "human" | "ai",
                    "content": "Nội dung tin nhắn"
                }
        """
        return self.history

    def save_to_file(self):
        """Lưu lịch sử hội thoại hiện tại ra file JSON (đồng bộ)."""
        try:
            # Đảm bảo thư mục tồn tại
            os.makedirs(os.path.dirname(SYMPTOM_MEMORY_CACHE_DIR), exist_ok=True)
            with open(SYMPTOM_MEMORY_CACHE_DIR, "w", encoding="utf-8") as f:
                json.dump(self.history, f, ensure_ascii=False, indent=4)
        except Exception as e:
            # Fallback logger if possible
            print(f"Error saving symptom memory: {e}")

    async def save_to_file_async(self):
        """Lưu lịch sử hội thoại hiện tại ra file JSON (bất đồng bộ)."""
        await asyncio.to_thread(self.save_to_file)

    async def load_from_file_async(self) -> List[Dict[str, str]]:
        """Tải lịch sử hội thoại từ file JSON (bất đồng bộ)."""
        return await asyncio.to_thread(self.load_from_file)

    def load_from_file(self) -> List[Dict[str, str]]:
        """Tải lịch sử hội thoại từ file JSON nếu tồn tại.

        Nếu file không tồn tại, history sẽ được khởi tạo là danh sách rỗng.

        Returns:
            List[Dict[str, str]]: Danh sách tin nhắn đã load, mỗi tin nhắn có dạng:
                {
                    "role": "human" | "ai",
                    "content": "Nội dung tin nhắn"
                }
        """
        try:
            if os.path.exists(SYMPTOM_MEMORY_CACHE_DIR):
                with open(SYMPTOM_MEMORY_CACHE_DIR, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                    if content:  # nếu file không rỗng
                        self.history = json.loads(content)
                    else:
                        self.history = []
            else:
                self.history = []
        except (FileNotFoundError, json.JSONDecodeError):
            self.history = []
        return self.history

    def get_parsed_history(self) -> str:
        """Lấy toàn bộ nội dung tin nhắn từ lịch sử (chỉ trường 'content').

        Returns:
            str: Chuỗi gồm tất cả nội dung tin nhắn, mỗi tin nhắn trên một dòng.
        """
        return "\n".join(msg["content"] for msg in self.history)
