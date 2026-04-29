import base64
import os
from typing import Optional

from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.status import HTTP_401_UNAUTHORIZED

class BasicAuthMiddleware(BaseHTTPMiddleware):
    def __init__(
        self,
        app,
        username: Optional[str] = None,
        password: Optional[str] = None,
        exclude_paths: list = None,
        exclude_methods: list = None,
    ):
        super().__init__(app)
        self.username = username or os.environ.get("BASIC_AUTH_USERNAME", "admin")
        self.password = password or os.environ.get("BASIC_AUTH_PASSWORD", "password")
        self.exclude_paths = exclude_paths or ["/", "/health"]
        self.exclude_methods = exclude_methods or ["GET"]

    async def dispatch(self, request: Request, call_next):
        # Skip authentication for excluded paths and methods
        if request.method in self.exclude_methods or any(request.url.path.startswith(path) for path in self.exclude_paths):
            return await call_next(request)

        # Check for Authorization header
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Basic "):
            raise HTTPException(
                status_code=HTTP_401_UNAUTHORIZED,
                detail="Not authenticated",
                headers={"WWW-Authenticate": "Basic"},
            )

        # Decode and verify credentials
        try:
            auth_decoded = base64.b64decode(auth_header[6:]).decode("utf-8")
            username, password = auth_decoded.split(":")
            if username != self.username or password != self.password:
                raise HTTPException(
                    status_code=HTTP_401_UNAUTHORIZED,
                    detail="Invalid credentials",
                    headers={"WWW-Authenticate": "Basic"},
                )
        except Exception:
            raise HTTPException(
                status_code=HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials",
                headers={"WWW-Authenticate": "Basic"},
            )

        return await call_next(request)