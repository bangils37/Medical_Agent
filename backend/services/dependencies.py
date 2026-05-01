from functools import lru_cache
from typing import Optional

from backend.config.constants import (
    get_llm_config_path, 
    TAVILY_API_KEY_ENV, 
    BACKEND_DB_SERVICE_URL_ENV, 
    BACKEND_DB_SERVICE_USER_ENV, 
    BACKEND_DB_SERVICE_PASS_ENV
)
from backend.services.llm.llm_service import LLMService
from backend.services.prompt_management.prompt_service import PromptService

@lru_cache(maxsize=1)
def get_llm_service(version: str = "v1") -> LLMService:
    """Get LLM service instance."""
    return LLMService(config_path=get_llm_config_path())

@lru_cache(maxsize=1)
def get_prompt_service() -> PromptService:
    """Get Prompt service instance."""
    return PromptService()

@lru_cache(maxsize=1)
def get_tavily_service() -> "TavilyService":
    """Get Tavily service instance."""
    from backend.services.tavily_service import TavilyService
    return TavilyService(api_key=TAVILY_API_KEY_ENV)

@lru_cache(maxsize=1)
def get_api_medical_workflow_service() -> "APIMedicalWorkflowService":
    """Get the low-level API Medical Service instance."""
    from backend.services.medical_workflow.api_medical_workflow_service import APIMedicalWorkflowService
    return APIMedicalWorkflowService(
        base_url=BACKEND_DB_SERVICE_URL_ENV,
        username=BACKEND_DB_SERVICE_USER_ENV,
        password=BACKEND_DB_SERVICE_PASS_ENV
    )


