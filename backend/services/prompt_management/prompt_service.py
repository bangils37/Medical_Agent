import asyncio
import os
import logging
from typing import Optional, Any
try:
    from opik import Opik
except ImportError:
    Opik = None

logger = logging.getLogger(__name__)

class PromptService:
    _instance = None
    _client_instance: Optional[Opik] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(PromptService, cls).__new__(cls)
        return cls._instance

    @classmethod
    def get_client(cls) -> Optional[Opik]:
        if not os.getenv("OPIK_API_KEY"):
            return None
        if cls._client_instance is None:
            project_name = os.getenv("OPIK_PROJECT_NAME", "Default")
            try:
                cls._client_instance = Opik(project_name=project_name)
            except Exception as e:
                logger.error(f"Failed to init Opik: {e}")
                return None
        return cls._client_instance

    def get_prompt_by_name(self, name: str) -> Optional[Any]:
        """
        Lấy prompt theo tên. Thử lấy từ Opik trước, nếu không được thì thử local.
        """
        # 1. Try Opik
        client = self.get_client()
        if client:
            try:
                prompt_obj = client.get_prompt(name)
                if prompt_obj:
                    return prompt_obj
            except Exception:
                pass
        
        # 2. Try Local
        return self._get_local_prompt(name)

    async def get_prompt_by_name_async(self, name: str) -> Optional[Any]:
        """
        Asynchronously get prompt by name.
        """
        # Opik client is currently sync, but we can offload it too
        return await asyncio.to_thread(self.get_prompt_by_name, name)

    def _get_local_prompt(self, name: str) -> Optional[Any]:
        mapping = {
            "backend.agents.medical_agent.agent.system_prompt.vi": "vi/medical_agent.md",
            "backend.agents.orchestrator_agent.agent.system_prompt.vi": "vi/orchestrator_agent.md",
            "backend.agents.medical_agent.graph.nodes.query_analysis_node.system_prompt.vi": "vi/query_analysis.md",
            "backend.agents.medical_agent.graph.nodes.reasoning_node.system_prompt.vi": "vi/reasoning.md",
            "backend.agents.medical_agent.graph.nodes.summarization_node.system_prompt.vi": "vi/summarization.md",
            "backend.agents.medical_agent.graph.nodes.grounding_output_node.system_prompt.vi": "vi/grounding.md",
            "medical_agent_testing": "vi/safety.md",
            "user_information.anonymous.vi": "vi/user_information_anonymous.md",
            "user_information.valid.vi": "vi/user_information_valid.md"
        }
        
        file_rel_path = mapping.get(name)
        
        # Logic đoán đường dẫn nếu không có trong mapping
        if not file_rel_path:
            parts = name.split(".")
            if len(parts) >= 2:
                lang = parts[-1]
                if lang in ["vi", "en"]:
                    base_name = parts[-2]
                    if base_name == "system_prompt" and len(parts) >= 3:
                        base_name = parts[-3]
                    file_rel_path = f"{lang}/{base_name}.md"

        if file_rel_path:
            current_dir = os.path.dirname(os.path.abspath(__file__))
            backend_root = os.path.abspath(os.path.join(current_dir, "..", ".."))
            full_path = os.path.join(backend_root, "config", "prompts", file_rel_path)
            
            if os.path.exists(full_path):
                try:
                    with open(full_path, "r", encoding="utf-8") as f:
                        content = f.read().strip()
                        
                        class MockPrompt:
                            def __init__(self, p):
                                self.prompt = p
                            def format(self, **kwargs):
                                res = self.prompt
                                for k, v in kwargs.items():
                                    res = res.replace("{{" + k + "}}", str(v))
                                    res = res.replace("{" + k + "}", str(v))
                                return res
                        
                        logger.info(f"Loaded local markdown prompt for: {name}")
                        return MockPrompt(content)
                except Exception as e:
                    logger.error(f"Error loading local prompt {name} from {full_path}: {e}")
        
        logger.warning(f"Prompt not found (Opik & Local): {name}")
        return None

    def get_prompt_by_path(self, file_path: str, name: str) -> Optional[Any]:
        return self.get_prompt_by_name(name)

def get_prompt_service():
    return PromptService()
