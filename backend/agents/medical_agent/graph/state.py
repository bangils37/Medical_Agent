from typing import TypedDict, Annotated, List, Any
from backend.app.core.state import HouseholdState
import operator

class SubgraphMedicalState(TypedDict):
    """
    Trạng thái riêng cho Subgraph Y tế.
    Giúp cô lập dữ liệu của Agent y tế với Global State.
    """
    state: HouseholdState
    node_responses: Annotated[List[Any], operator.add]
    question_type: str
    health_report: str
