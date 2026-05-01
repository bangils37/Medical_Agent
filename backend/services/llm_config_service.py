"""
Centralized LLM configuration service for all backend services.
This service provides a unified way to get LLM configurations from version configs.
"""
from typing import Dict, Any, Optional, List
from langchain_openai import ChatOpenAI

from backend.config.version_loader import load_version_config
from backend.services.dependencies import get_llm_service
from backend.utils.enhanced_logging import get_logger

logger = get_logger(__name__)

class LLMConfigService:
    """Service to manage LLM configurations for all backend services."""
    
    def __init__(self, version: str = "v1"):
        self.version = version
        self.version_config = load_version_config(version)
    
    def get_service_llm_config(self, service_name: str) -> Dict[str, Any]:
        """Get LLM configuration for a specific service.
        
        Args:
            service_name: Name of the service (e.g., 'entertainment_service', 'medical_service')
            
        Returns:
            Dictionary with model configuration including model, backup_models, temperature, etc.
        """
        config = self.version_config.get_service_config(service_name)
        
        if not config:
            # Fallback to default llm config if service-specific config not found
            logger.warning(f"No specific config found for {service_name}, using default llm config")
            config = self.version_config.get_service_config("llm")
        
        # Provide sensible defaults
        return {
            "model": config.get("model", "google:gemma-4-26b-a4b-it"),
            "backup_models": config.get("backup_models", ["gpt-5-nano", "gpt-4o"]),
            "temperature": config.get("temperature", 0.7),
            "max_tokens": config.get("max_tokens", 1000),
            "available_models": config.get("available_models", ["google:gemma-4-26b-a4b-it", "gpt-5-nano", "gpt-4o"])
        }
    
    def create_llm_client(self, service_name: str, **model_kwargs) -> ChatOpenAI:
        """Create an LLM client with fallbacks for a specific service.
        
        Args:
            service_name: Name of the service
            **model_kwargs: Additional model configuration parameters
            
        Returns:
            ChatOpenAI client with configured fallbacks
        """
        config = self.get_service_llm_config(service_name)
        
        # Override config with any provided kwargs
        temperature = model_kwargs.get("temperature", config["temperature"])
        max_tokens = model_kwargs.get("max_tokens", config["max_tokens"])
        
        main_model = config["model"]
        backup_models = config["backup_models"]
        
        # Create the model kwargs
        model_config = {
            "temperature": temperature,
            "max_tokens": max_tokens,
            **model_kwargs  # Allow override of other parameters
        }
        
        llm_service = get_llm_service(self.version)
        
        # Create main client with appropriate provider
        if ":" in main_model:
            main_client = llm_service.get_client2(main_model, **model_config)
        elif main_model == "gpt-5-nano":
            main_client = llm_service.get_client2(f"azure_gpt5:{main_model}", **model_config)
        else:
            main_client = llm_service.get_client2(f"azure:{main_model}", **model_config)
        
        # Create fallback clients
        if backup_models:
            fallback_clients = []
            for backup_model in backup_models:
                try:
                    if ":" in backup_model:
                        fallback_client = llm_service.get_client2(backup_model, **model_config)
                    elif backup_model == "gpt-5-nano":
                        fallback_client = llm_service.get_client2(f"azure_gpt5:{backup_model}", **model_config)
                    else:
                        fallback_client = llm_service.get_client2(f"azure:{backup_model}", **model_config)
                    fallback_clients.append(fallback_client)
                except Exception as e:
                    logger.warning(f"Failed to create fallback client for {backup_model}: {e}")
            
            if fallback_clients:
                main_client = main_client.with_fallbacks(fallback_clients)

        
        logger.info(f"Created LLM client for {service_name} with model {main_model} and {len(backup_models)} fallbacks")
        return main_client
    
    def get_model_hierarchy(self, service_name: str) -> List[str]:
        """Get the complete model hierarchy for a service.
        
        Args:
            service_name: Name of the service
            
        Returns:
            List of models in order of preference (main model first, then backups)
        """
        config = self.get_service_llm_config(service_name)
        return [config["model"]] + config["backup_models"]
    
    def update_version(self, version: str):
        """Update the version configuration.
        
        Args:
            version: New version to use
        """
        self.version = version
        self.version_config = load_version_config(version)
        logger.info(f"Updated LLMConfigService to version: {version}")


# Global instance - can be updated per request
_llm_config_service: Optional[LLMConfigService] = None

def get_llm_config_service(version: str = "v1") -> LLMConfigService:
    """Get the LLM configuration service for a specific version.
    
    Args:
        version: Version to use for configuration
        
    Returns:
        LLMConfigService instance for the specified version
    """
    global _llm_config_service
    
    # Create new instance if version changed or doesn't exist
    if _llm_config_service is None or _llm_config_service.version != version:
        _llm_config_service = LLMConfigService(version)
    
    return _llm_config_service

def create_service_llm_client(service_name: str, version: str = "v1", **model_kwargs) -> ChatOpenAI:
    """Convenience function to create an LLM client for a service.
    
    Args:
        service_name: Name of the service
        version: Version configuration to use
        **model_kwargs: Additional model configuration parameters
        
    Returns:
        ChatOpenAI client with configured fallbacks
    """
    config_service = get_llm_config_service(version)
    return config_service.create_llm_client(service_name, **model_kwargs)
