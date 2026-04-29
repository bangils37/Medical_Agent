"""
FastAPI middleware for request tracing and timing
"""
import time
import uuid
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.types import ASGIApp

from backend.utils.enhanced_logging import (
    get_logger, set_context, generate_trace_id, 
    log_timing, push_operation, pop_operation
)

logger = get_logger(__name__)
logger.info("RequestTracingMiddleware module loaded")

class RequestTracingMiddleware(BaseHTTPMiddleware):
    """
    Middleware that:
    1. Generates a trace_id for each request if not provided
    2. Measures request duration
    3. Logs request info at start/end
    4. Propagates context through the request
    """
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
        
    async def dispatch(self, request: Request, call_next):
        # Get or generate trace_id
        trace_id = request.headers.get('X-Trace-ID') or generate_trace_id()
        
        # Try to extract user ID from headers or auth token
        user_id = request.headers.get('X-User-ID', "unknown")
        session_id = request.headers.get('X-Session-ID', "unknown")
        
        # Set context for this request
        set_context(trace_id=trace_id, user_id=user_id, session_id=session_id)
        
        # Request operation name
        operation_name = f"http.{request.method.lower()}.{request.url.path.strip('/').replace('/', '.')}"
        
        # Push operation to stack with request metadata
        push_operation(operation_name)
        # push_operation(operation_name, {
        #     'method': request.method,
        #     'path': request.url.path,
        #     'query': str(request.query_params),
        #     'client_ip': request.client.host if request.client else None,
        #     'user_agent': request.headers.get('User-Agent', ''),
        #     'content_type': request.headers.get('Content-Type', ''),
        #     'event': 'request_started'
        # })
        
        
        # Process request with timing context manager
        extra_fields = {
            'method': request.method,
            'path': request.url.path,
            'event': 'http_request_start'
        }
        
        logger.info(f"Incoming {request.method} request to {request.url.path}", extra={'extra_fields': extra_fields, 'event': 'http_request_start'})
        
        with log_timing(logger, operation_name, extra_fields=extra_fields, event='http_request_end'):
            try:
                response = await call_next(request)
                status = response.status_code
                status_text = "success" if 200 <= status < 400 else "error"
                
                # Add status to extra fields for the log_timing context
                extra_fields.update({
                    'status_code': status,
                    'status': status_text
                })
                
            except Exception as exc:
                logger.exception("Request failed with unhandled exception")
                status = 500
                status_text = "error"
                extra_fields.update({
                    'status_code': status,
                    'status': status_text,
                    'error': str(exc)
                })
                # Pop operation from stack
                pop_operation()
                raise
                
        # Pop operation from stack (happens after log_timing ends)
        pop_operation()
        
        # Add trace ID and timing info to response headers
        response.headers['X-Trace-ID'] = trace_id
        
        return response


class HouseholdStateMiddleware(BaseHTTPMiddleware):
    """
    Middleware that extracts session_id from HouseholdState if available
    and integrates with the enhanced logging system.
    
    This middleware should be applied AFTER RequestTracingMiddleware to ensure
    the trace_id is already set in the context.
    """
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
        
    async def dispatch(self, request: Request, call_next):
        # Extract state information from request if possible
        try:
            # This could be extracted from session, cookies, or headers
            # depending on how your application manages state
            session_id = request.headers.get('X-Session-ID') or request.cookies.get('session_id')
            
            if session_id:
                # Update the context with the session ID
                context = {'session_id': session_id}
                set_context(**context)
                
                # Log the session association
                logger.debug(f"Associated request with session: {session_id}",
                            extra={'extra_fields': {
                                'event': 'session_associated',
                                'session_id': session_id
                            }})
        except Exception as e:
            logger.warning(f"Error extracting session context: {str(e)}")
            
        # Process the request
        response = await call_next(request)
        
        # Return the response
        return response
