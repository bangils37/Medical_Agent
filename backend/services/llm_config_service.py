import logging
import os
from typing import Dict, Any, Optional

import json

logger = logging.getLogger(__name__)

class LLMConfigService:
    """
    Dịch vụ quản lý cấu hình LLM tập trung.
    """

    def __init__(self):
        self.default_model = os.getenv("DEFAULT_LLM_MODEL", "gpt-4o")
        self.temperature = float(os.getenv("DEFAULT_LLM_TEMP", "0.2"))
        self.config_path = os.path.join(os.path.dirname(__file__), "..", "config", "llm_config.json")
        self.configs = self._load_configs()

    def _load_configs(self) -> Dict[str, Any]:
        """Load configs từ file JSON."""
        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load llm_config.json: {e}")
            return {}

    def get_model_config(self, model_name: Optional[str] = None) -> Dict[str, Any]:
        """Lấy cấu hình cho một model cụ thể."""
        model = model_name or self.default_model
        
        # Tìm kiếm trong các provider
        for provider, info in self.configs.items():
            if model in info.get("models", {}):
                config = info["models"][model].copy()
                config["provider"] = provider
                config["model_name"] = model
                config["temperature"] = self.temperature
                return config
        
        # Fallback nếu không tìm thấy
        logger.warning(f"Model {model} not found in config, using fallback gpt-4o")
        return {
            "provider": "openai",
            "model_name": "gpt-4o",
            "context_window": 128000,
            "max_tokens": 4096,
            "temperature": self.temperature
        }

    # TODO: Thêm hàm tạo LangChain chat client từ config
