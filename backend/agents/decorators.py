import functools
import inspect
from typing import Callable, Optional

from backend.utils.enhanced_logging import get_logger, log_tool_call

AGENT_REGISTRY = {}
logger = get_logger(__name__)

def agent(name: str, include: bool = True):
    """
    Decorator for registering an agent in the system.
    
    Args:
        name: The name of the agent
        include: Whether to include in the graph or not
    """
    def wrap(cls):
        # Register the agent class
        cls.name = name
        cls.include_in_graph = include
        AGENT_REGISTRY[name] = cls
        
        # Log agent registration
        logger.debug(f"Registered agent: {name}", 
                    extra={'extra_fields': {
                        'event': 'agent_registered',
                        'agent_name': name,
                        'agent_module': getattr(cls, '__module__', None),
                        'include_in_graph': include
                    }})
        return cls
    return wrap


def tool(name: Optional[str] = None, description: Optional[str] = None):
    """
    Decorator for instrumenting tools with logging and metrics.
    
    Args:
        name: Optional custom name for the tool (defaults to function name)
        description: Optional description of the tool
    
    Usage:
        @tool(name="weather_lookup", description="Get weather for a location")
        def get_weather(location: str):
            # tool implementation
    """
    def decorator(func: Callable) -> Callable:
        func_name = name or func.__name__
        func_desc = description or inspect.getdoc(func) or f"Tool function: {func_name}"
        
        # Wrap the function with logging
        wrapped = log_tool_call(logger)(func)
        
        # Add metadata attributes to the function
        wrapped.__tool_name__ = func_name
        wrapped.__tool_description__ = func_desc
        
        # Log tool registration
        logger.debug(f"Registered tool: {func_name}", 
                    extra={'extra_fields': {
                        'event': 'tool_registered',
                        'tool_name': func_name,
                        'tool_module': getattr(func, '__module__', None)
                    }})
        
        return wrapped
    return decorator


@functools.lru_cache(maxsize=1)
def get_registered_agents():
    """Get the dictionary of all registered agents"""
    return AGENT_REGISTRY