"""Node registration module for the Medical Assistant Subgraph.
This module provides a decorator to register node classes implementing
`MedicalAssistantNodeInterface` into a central registry, as well as a function
to retrieve all registered nodes.
The registry is used when building the state graph for the Medical Assistant
Agent to determine which nodes are available and how they connect.
"""

from typing import Any, Dict
from backend.agents.medical_agent.graph.node_interface import MedicalAssistantNodeInterface
from backend.utils.logging import get_logger

logger = get_logger(__name__)

__nodes_register: Dict[str, MedicalAssistantNodeInterface] = {}


def register_node(node_class: MedicalAssistantNodeInterface):
    """Register a node class into the global node registry.
    This function is intended to be used as a class decorator. The node
    class must inherit from `MedicalAssistantNodeInterface`, define a class
    attribute `name`, and implement a callable `run` method.
    Args:
        node_class (MedicalAssistantNodeInterface): The node class to register.
    Returns:
        MedicalAssistantNodeInterface: The original node class, unmodified.
    Raises:
        TypeError: If `node_class` is not a subclass of MedicalAssistantNodeInterface.
        AttributeError: If `node_class` does not have a `name` attribute.
        AttributeError: If `node_class` does not have a callable `run` method.
    """
    if not issubclass(node_class, MedicalAssistantNodeInterface):
        raise TypeError(f"{node_class.__name__} must be a subclass of MedicalAssistantNodeInterface")

    if not hasattr(node_class, 'name'):
        raise AttributeError(f"{node_class.__name__} must have a 'name' attribute")

    if not hasattr(node_class, 'run') or not callable(node_class.run):
        raise AttributeError(f"{node_class.__name__} must have a callable 'run' method")

    __nodes_register[node_class.name] = node_class
    return node_class


def get_nodes_register():
    """Retrieve the dictionary of all registered nodes.
    Returns:
        dict[str, MedicalAssistantNodeInterface]: Mapping of node names to
        their corresponding node classes.
    """
    return __nodes_register
