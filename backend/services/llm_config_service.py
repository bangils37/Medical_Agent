import logging
import os
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class LLMConfigService:
    """
    Dịch vụ quản lý cấu hình LLM tập trung.
    Giúp chuyển đổi giữa các provider (OpenAI, Anthropic, Google, ...) dễ dàng hơn.
    """

    def __init__(self):
        self.default_model = os.getenv("DEFAULT_LLM_MODEL", "gpt-4o")
        self.temperature = float(os.getenv("DEFAULT_LLM_TEMP", "0.2"))

    def get_model_config(self, model_name: Optional[str] = None) -> Dict[str, Any]:
        """Lấy cấu hình cho một model cụ thể."""
        model = model_name or self.default_model
        
        # Tạm thời cấu hình cứng ở đây, sau này sẽ chuyển sang file json/yaml
        configs = {
            "gpt-4o": {
                "provider": "openai",
                "max_tokens": 4096,
                "context_window": 128000
            },
            "gpt-3.5-turbo": {
                "provider": "openai",
                "max_tokens": 2048,
                "context_window": 16385
            },
            "claude-3-haiku": {
                "provider": "anthropic",
                "max_tokens": 4096,
                "context_window": 200000
            }
        }
        
        config = configs.get(model, configs["gpt-4o"])
        config["model_name"] = model
        config["temperature"] = self.temperature
        
        return config

    # TODO: Thêm hàm tạo LangChain chat client từ config
