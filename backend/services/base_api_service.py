import json
import logging
from typing import Dict, Any, Optional
import httpx
import base64

logger = logging.getLogger(__name__)

class BaseApiService:
    """Base class for API services with authentication support, replacing the old HttpAdapter logic."""
    
    def __init__(self, name: str, base_url: str, username: Optional[str] = None, password: Optional[str] = None):
        self.name = name
        self.base_url = base_url
        self.username = username
        self.password = password
        self.token: Optional[str] = None
        self.headers = {"Content-Type": "application/json"}
        self.is_authenticated = False
        self._client: Optional[httpx.AsyncClient] = None
        
    async def _ensure_client(self) -> httpx.AsyncClient:
        """Ensure HTTP client is initialized"""
        if self._client is None:
            # verify=False to match previous behavior for some local/internal endpoints
            self._client = httpx.AsyncClient(timeout=httpx.Timeout(5.0), verify=False)
        return self._client
    
    async def _authenticate(self):
        """Authenticate with API to get token (async)"""
        if not self.username or not self.password:
            self.is_authenticated = True # Assume no auth needed if no credentials
            return

        try:
            auth_url = f"{self.base_url}/api/authenticate"
            auth_data = {
                "username": self.username,
                "password": self.password,
                "rememberMe": True
            }
            
            logger.info(f"Authenticating {self.name} service at {auth_url}")
            client = await self._ensure_client()
            response = await client.post(auth_url, json=auth_data, timeout=3.0)
            
            if response.status_code == 200:
                try:
                    self.token = response.json().get("id_token")
                except json.JSONDecodeError:
                    self.token = None
                
                if self.token:
                    self.headers["Authorization"] = f"Bearer {self.token}"
                    self.is_authenticated = True
                    logger.info(f"{self.name} authentication successful")
                else:
                    logger.error(f"{self.name} authenticated but no token received")
                    self._setup_basic_auth()
            else:
                logger.warning(f"{self.name} token auth failed (code {response.status_code}), trying Basic Auth")
                self._setup_basic_auth()
                
        except Exception as e:
            logger.error(f"{self.name} authentication error: {e}")
            self._setup_basic_auth()
    
    def _setup_basic_auth(self):
        """Setup Basic authentication as fallback"""
        if self.username and self.password:
            auth_string = f"{self.username}:{self.password}"
            encoded_auth = base64.b64encode(auth_string.encode()).decode()
            self.headers["Authorization"] = f"Basic {encoded_auth}"
            logger.info(f"{self.name} basic authentication setup")
        self.is_authenticated = True
    
    async def _request(self, method: str, url_path: str, **kwargs):
        """Helper for async HTTP calls with authentication handling and 401 retry"""
        client = await self._ensure_client()
        
        if not self.is_authenticated:
            await self._authenticate()
            
        url = f"{self.base_url}{url_path}" if url_path.startswith("/") else url_path
        
        # Merge headers
        headers = kwargs.pop("headers", {}) or {}
        merged_headers = {**self.headers, **headers}
        
        try:
            response = await client.request(method.upper(), url, headers=merged_headers, **kwargs)
            
            if response.status_code == 401:
                logger.warning(f"{self.name} token expired, re-authenticating...")
                await self._authenticate()
                merged_headers = {**self.headers, **headers}
                response = await client.request(method.upper(), url, headers=merged_headers, **kwargs)
            
            return response
        except Exception as e:
            logger.error(f"Error in {self.name} request to {url}: {e}")
            raise

    def _handle_response(self, response: httpx.Response, error_message: str):
        """Handle API response and process errors"""
        try:
            response.raise_for_status()
            if response.content:
                try:
                    return response.json()
                except json.JSONDecodeError:
                    return response.text
            return {"status_code": response.status_code, "data": {}}
        except httpx.HTTPStatusError as e:
            logger.error(f"{error_message}: {e}")
            logger.error(f"Response content: {response.text}")
            return {"error": str(e), "status_code": response.status_code, "data": {}}

    @staticmethod
    def _unwrap_data(payload: Any) -> Any:
        """Unwrap {code,message,data} envelope if present."""
        if isinstance(payload, dict) and "data" in payload and any(k in payload for k in ["code", "message"]):
            return payload.get("data")
        return payload

    @staticmethod
    def _is_success_envelope(payload: Any) -> bool:
        """Interpret success from envelope."""
        try:
            if isinstance(payload, dict):
                if "code" in payload:
                    return 200 <= payload.get("code") < 300
                if "success" in payload:
                    return bool(payload.get("success"))
            return True
        except Exception:
            return True

    async def close(self):
        """Close the HTTP client"""
        if self._client:
            await self._client.aclose()
            self._client = None
