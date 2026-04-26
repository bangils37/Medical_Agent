from typing import Any, Dict
# from langgraph.graph import StateGraph, START, END
from backend.agents.medical_agent.graph.state import SubgraphMedicalState

def build_graph(llm: Any, main_agent: Any):
    """
    Khởi tạo cấu trúc Graph cho Medical Agent.
    Hiện tại chỉ là khung xương để chuẩn bị định nghĩa các nodes.
    """
    # graph = StateGraph(SubgraphMedicalState)
    
    # TODO: Sẽ thêm nodes và edges ở commit sau
    # graph.add_node("EntryNode", ...)
    
    logger_info = "Initializing Medical Graph Builder..."
    print(logger_info)
    
    return None # Placeholder
