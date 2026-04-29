"""Builds the state graph for the Medical Assistant Subgraph.
"""

from typing import Any, Literal, Dict

from langgraph.graph import StateGraph, START, END
from langchain_core.runnables import RunnableLambda

from backend.agents.medical_agent.graph.node_register import get_nodes_register
from backend.agents.medical_agent.graph.state import SubgraphMedicalState
from backend.agents.base import SubAgent
from . import nodes # Trigger registration
from backend.utils.logging import get_logger
from backend.utils.enhanced_logging import log_timing

logger = get_logger(__name__)


def build_graph(llm: Any, main_agent: SubAgent):
    """Builds the state graph for the Medical Assistant Subgraph.
    Args:
        llm (Any): The language model to use for generating responses.
        main_agent (SubAgent): The main agent managing the subgraph.
    Returns:
        CompiledStateGraph: The constructed state graph for the Medical Assistant Subgraph.
    Raises:
        ValueError: If no nodes are registered in the Medical Assistant Subgraph.
    """
    nodes = get_nodes_register()
    if not nodes:
        raise ValueError("No nodes registered in the Medical Assistant Subgraph.")
    logger.info(f"Building graph with nodes: {list(nodes.keys())}")

    nodes_run = {}

    for name, node_class in nodes.items():
        if name == "ReasoningNode":
            async def make_gen_node(state, config: Any = None, cls=node_class, node_name=name):
                # Extract version_config from graph configuration
                version_config = None
                if config and isinstance(config, dict) and "configurable" in config:
                    version_config = config["configurable"].get("version_config")
                
                instance = cls(version_config=version_config)
                # Ghi lại thời gian bắt đầu thực thi node
                with log_timing(logger, f"Node.{node_name}", event="node_execution"):
                    async for chunk in instance.run(state):
                        yield chunk
            nodes_run[name] = make_gen_node
        else:
            async def make_normal_node(state, config: Any = None, cls=node_class, node_name=name):
                # Extract version_config from graph configuration
                version_config = None
                if config and isinstance(config, dict) and "configurable" in config:
                    version_config = config["configurable"].get("version_config")
                
                instance = cls(version_config=version_config)
                with log_timing(logger, f"Node.{node_name}", event="node_execution"):
                    return await instance.run(state)
            nodes_run[name] = make_normal_node

    # Path function that returns a key we will map
    def detect_question_type(state) -> Literal["image", "text"]:
        # tùy vào logic của bạn, bạn có thể trả về "image" hoặc "text"
        question_type = state.get("question_type", "text")
        if question_type == "image":
            return "image"
        return "text"
    
    # Hàm cho entry node
    async def entry_node(state: SubgraphMedicalState) -> Dict[str, Any]:
        user_input = getattr(state.get("state", {}), "user_input", "")
        if isinstance(user_input, list) and any(
            isinstance(item, dict) and item.get("type") == "image_url"
            for item in user_input
        ):
            return {"question_type": "image"}
        return {"question_type": "text"}

    # Tạo graph
    graph = StateGraph(SubgraphMedicalState)

    # Entry point
    graph.add_node("EntryNode", entry_node)
    graph.set_entry_point("EntryNode")  
    
    # Thêm reasoning node
    graph.add_node("ReasoningNode", nodes_run["ReasoningNode"])
    
    # Nodes xử lý image
    graph.add_node("ImageAnalysisNode", nodes_run["ImageAnalysisNode"])
    graph.add_edge("ImageAnalysisNode", "ReasoningNode")

    # Nodes xử lý text
    graph.add_node("QueryAnalysisNode", nodes_run["QueryAnalysisNode"])
    graph.add_edge("QueryAnalysisNode", "ReasoningNode")

    # conditional routing sử dụng path + path_map
    graph.add_conditional_edges(
        "EntryNode",
        detect_question_type,  # đây là path
        {
            "image": "ImageAnalysisNode",
            "text": "QueryAnalysisNode"
        }
    )

    return graph.compile()
