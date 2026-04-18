import functools
import logging

logger = logging.getLogger(__name__)

AGENT_REGISTRY = {}

def agent(name: str, include: bool = True):
    """
    Decorator để đăng ký agent vào hệ thống.
    """
    def wrap(cls):
        cls.name = name
        cls.include_in_graph = include
        AGENT_REGISTRY[name] = cls
        logger.info(f"Registered agent: {name}")
        return cls
    return wrap

def tool(name: str = None):
    """
    Decorator cho các tools của agent.
    """
    def decorator(func):
        func.name = name or func.__name__
        return func
    return decorator
