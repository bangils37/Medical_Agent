"""Interface for nodes in the Medical Assistant Subgraph.
"""

from langchain_core.language_models.chat_models import BaseChatModel
from backend.agents.medical_agent.graph.state import SubgraphMedicalState
from backend.utils.logging import get_logger
from typing import Any, Optional, Dict
from abc import ABC, abstractmethod

logger = get_logger(__name__)

class MedicalAssistantNodeInterface(ABC):
    """Interface class for Nodes in the Medical Assistant Subgraph.
    Attributes:
        name (str): The name of the node.
        include_in_graph (bool): Determines whether the node is included in the subgraph.
    """
    name: str
    include_in_graph: bool = True

    def __init__(self, main_agent: Any, name: str, llm: Optional[BaseChatModel] = None, **kwargs):
        """Initialize with name, language model, and the agent it belongs to.
        Args:
            main_agent (Any): The main agent that this node belongs to.
            name (str): The name of the node.
            llm (Optional[BaseChatModel]): The language model used by the node.
            **kwargs: Additional parameters for initialization.
        """
        self.name = name
        self.llm = llm
        self.main_agent = main_agent

    @abstractmethod
    async def run(self, state: SubgraphMedicalState, **kwargs):
        """Main execution method of the Node.
        Must be implemented by subclasses.
        Args:
            state (SubgraphMedicalState): The current state of the subgraph.
            **kwargs: Additional parameters for the method.
        """
        pass
