import json
import logging
import os
from functools import lru_cache
from typing import Any, Dict, Optional

import httpx
from langchain.chat_models import init_chat_model
from langchain_openai import ChatOpenAI, AzureChatOpenAI

from backend.services.llm.llm_callback_handler import LoggingLLMCallbackHandler, Verbosity

logger = logging.getLogger('llm_service')

class LLMService:
    """
    Flexible service to manage and create LLM clients (e.g., OpenAI, Azure, custom APIs)
    based on dynamic configuration.

    Configuration file format (JSON):
    {
        "providerKey": {
            "type": "openai",                        # Type of client (openai, azure)
            "model_available": ["gemma-4-26b-a4b-it", "gemini-2.0-flash"], # Supported models
            "default_model": "gemma-4-26b-a4b-it",               # Default model to use
            "api_key_env": "OPENAI_API_KEY",        # Environment variable for API key (optional)
            "api_key": null,                        # Optional hardcoded API key
            "endpoint_env": "OPENAI_API_BASE",      # Environment variable for endpoint/base (optional)
            "endpoint": null,                       # Direct endpoint URL (e.g., for Ollama or custom APIs)
            "proxy": null                           # Proxy configuration (optional, e.g., "http://proxy:3128")
        }
    }
    """

    def __init__(self, config_path: str):
        self.config_path = config_path
        self.config = self._load_config()
        # Cache for initialized clients to avoid repeated expensive initialization
        self._client_cache: Dict[str, Any] = {}
        # Cache for HTTP clients to reuse connections
        self._http_client_cache: Dict[str, httpx.Client] = {}
        self._async_http_client_cache: Dict[str, httpx.AsyncClient] = {}

    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from a JSON file."""
        if not os.path.exists(self.config_path):
            raise FileNotFoundError(f"Configuration file not found: {self.config_path}")
        with open(self.config_path, "r", encoding="utf-8") as f:
            return json.load(f)
    
    def get_client(self, provider_key: str, model: Optional[str] = None, **kwargs):
        """
        Get a LangChain client based on the provider configuration.
        Uses caching to avoid expensive re-initialization.

        Args:
            provider_key (str): The key for the provider in the config file (e.g., "openai", "azure1").
            model (Optional[str]): The specific model to use (defaults to the "default_model").

        Returns:
            LangChain BaseChatModel: LangChain-compliant client (e.g., `ChatOpenAI` or `AzureChatOpenAI`).
        """
        if provider_key not in self.config:
            raise ValueError(f"Provider '{provider_key}' not found in configuration.")

        # Extract provider configuration
        provider_config = self.config[provider_key]
        provider_type = provider_config.get("type", "openai").lower()  # Default type is "openai"
        model = model or provider_config.get("default_model")

        # Generate cache key including kwargs for uniqueness
        kwargs_key = "_".join(f"{k}={v}" for k, v in sorted(kwargs.items()))
        cache_key = f"{provider_key}:{model}:{kwargs_key}" if kwargs_key else f"{provider_key}:{model}"
        
        # Return cached client if available
        if cache_key in self._client_cache:
            logger.debug(f"Returning cached LLM client for {cache_key}")
            return self._client_cache[cache_key]
        
        logger.debug(f"Creating new LLM client for {cache_key}")

        # Validate model availability
        if model not in provider_config.get("model_available", []):
            raise ValueError(
                f"Model '{model}' is not available for provider '{provider_key}'. "
                f"Available models: {provider_config.get('model_available', [])}"
            )

        # Extract API key
        api_key = provider_config.get("api_key") or os.getenv(provider_config.get("api_key_env"))
        if not api_key:
            raise ValueError(
                f"API key for provider '{provider_key}' is missing. "
                f"Set environment variable '{provider_config.get('api_key_env')}' or update the config."
            )

        # Extract endpoint (if any)
        endpoint = provider_config.get("endpoint") or os.getenv(provider_config.get("endpoint_env", "ENV"))

        # Get or create cached HTTP clients
        proxy = provider_config.get("proxy")
        http_client_key = f"{provider_key}:{proxy}" if proxy else provider_key
        
        if http_client_key not in self._http_client_cache:
            self._http_client_cache[http_client_key] = httpx.Client(proxy=proxy, verify=False) if proxy else httpx.Client(verify=False)
            
        if http_client_key not in self._async_http_client_cache:
            self._async_http_client_cache[http_client_key] = httpx.AsyncClient(proxy=proxy, verify=False) if proxy else httpx.AsyncClient(verify=False)
            
        http_client = self._http_client_cache[http_client_key]
        async_http_client = self._async_http_client_cache[http_client_key]

        handler = LoggingLLMCallbackHandler(
            logger=logger,
            verbosity=Verbosity.VERBOSE,  # change here to NORMAL, MINIMAL, DEBUG
            redact_patterns=[r"sk-[A-Za-z0-9-]+", r"api_key=[A-Za-z0-9=-]+"],
            external_sink=None,  # or provide your function to push metrics/logs
        )

        # Create corresponding client based on type
        client = None
        
        if provider_type == "openai":
            if endpoint:
                client = ChatOpenAI(
                    model=model,
                    api_key=api_key,
                    base_url=endpoint,
                    http_client=http_client,
                    http_async_client=async_http_client,
                    callbacks=[handler],
                    **kwargs
                )
            else:
                client = ChatOpenAI(
                    model=model,
                    api_key=api_key,
                    http_client=http_client,
                    http_async_client=async_http_client,
                    callbacks=[handler],
                    **kwargs
                )
            
        elif provider_type == "azure":
            if not endpoint:
                raise ValueError(
                    f"Azure OpenAI configuration requires an endpoint. Ensure it is set for '{provider_key}'.")

            deployment = model
            # Get API version if specified
            api_version = provider_config.get("api_version") or os.getenv(provider_config.get("api_version_env"))

            # print(f"Creating Azure OpenAI client with deployment: {deployment}, endpoint: {endpoint}, api_version: {api_version}")

            client = AzureChatOpenAI(
                azure_deployment=deployment,  # Use deployment name
                api_key=api_key,  # Use api_key, not credential
                azure_endpoint=endpoint,  # Use azure_endpoint, not base_url
                api_version=api_version,
                model=model,  # Model name for tracing/token counting
                http_client=http_client,
                http_async_client=async_http_client,
                # callbacks=[handler],
                **kwargs
            )
        
        elif provider_type == "google_genai":
            try:
                from langchain_google_genai import ChatGoogleGenerativeAI
                client = ChatGoogleGenerativeAI(
                    model=model,
                    google_api_key=api_key,
                    max_retries=kwargs.get("max_retries", 1),
                    callbacks=[handler],
                    **{k: v for k, v in kwargs.items() if k != "max_retries"}
                )
            except ImportError:
                logger.warning("langchain-google-genai not installed, falling back to init_chat_model")
                params = {
                    "model": model, 
                    "model_provider": "google_genai", 
                    "api_key": api_key, 
                    "max_retries": kwargs.get("max_retries", 1),
                    "callbacks": [handler]
                }
                params.update({k: v for k, v in kwargs.items() if k != "max_retries"})
                client = init_chat_model(**params)

        else:
            # raise ValueError(f"Unsupported provider type '{provider_type}' for '{provider_key}'.")
            params = {"model": f"{provider_type}:{model}", "callbacks": [handler]}
            if api_key:
                params["api_key"] = api_key
            if endpoint:
                params["endpoint"] = endpoint
                params["base_url"] = endpoint
            params.update(kwargs)
            
            client = init_chat_model(**params)
        
        # Cache the client before returning
        if client:
            self._client_cache[cache_key] = client
            logger.debug(f"Cached new LLM client for {cache_key}")
            
        return client

    @lru_cache(maxsize=128)
    def get_client2(self, provider_model: str, **kwargs):
        provider = provider_model.split(":")[0]
        model = ":".join(provider_model.split(":")[1:])
        return self.get_client(provider_key=provider, model=model, **kwargs)
    
    def list_providers(self) -> Dict[str, Any]:
        """List all available providers and their configuration."""
        return self.config