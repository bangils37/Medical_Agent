from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage
from langchain_core.language_models.chat_models import BaseChatModel

from backend.config.version_loader import VersionConfig
from backend.agents.base import SubAgent, HouseholdState
from backend.agents.decorators import agent
from backend.utils.enhanced_logging import log_agent_call
from backend.utils.logging import get_logger

from backend.agents.medical_agent.graph.builder import build_graph
from backend.agents.medical_agent.graph.state import SubgraphMedicalState

from typing import List, Callable, Any
import asyncio

logger = get_logger(__name__)

@agent(name="medical_agent")
class MedicalAgent(SubAgent):
    """Medical Agent.

    Attributes:
        main_llm (str): Name of the primary LLM model.
        backup_llm (str): Name of the backup LLM model.
        temperature (float): Temperature for the model.
        top_p (float): Top-p parameter for the model.
        max_tokens (int): Maximum number of tokens for the model.
        lang_format_type (str): Language format type for the model.
        output_format_type (str): Output format type for the model.
        present_format_type (str): Present format type for the model.
        _subgraph (StateGraph): Subgraph of the agent.
        _direct_tools (list): List of direct tools for the agent.
        name (str): Name of the agent.
        include_in_graph (bool): Whether to include in the main graph.
    """
    
    main_llm: str = "google:gemini-3.1-flash-lite-preview"
    backup_llm: str = "azure:gpt-4o"
    
    lang_format_type = "vi"

    name = None
    include_in_graph: bool = True

    _subgraph = None

    def get_tools(self) -> List[Callable]:
        """Method to retrieve the list of tools registered for the agent.

        Returns:
            List[Callable]: List of available tools.
        """
        return super().tools()

    async def build_params(self, household_state: HouseholdState) -> dict:
        """Add the parameters to the system prompt
        """
        # Default implementation of build_params for agents
        params = await self.build_default_params(household_state)
        params["events_list_str"] = "No events available (medical service disabled)."
        return params
    
    @log_agent_call(logger)
    def run(self, state: HouseholdState):
        self._subgraph = build_graph(self.llm, self)

        initial_state = SubgraphMedicalState(
            state=state,
            node_responses=[]
        )

        import concurrent.futures
        
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(self._subgraph.invoke, initial_state)
            try:
                subgraph_result = future.result(timeout=25)  # timeout 25 giây
            except concurrent.futures.TimeoutError:
                return {"result": "Hệ thống phản hồi quá chậm. Vui lòng thử lại sau."}
            except Exception as e:
                return {"result": f"Lỗi khi gọi subgraph: {e}"}

        if subgraph_result and "node_responses" in subgraph_result:
            node_responses = subgraph_result["node_responses"]
            if node_responses:
                last_response = node_responses[-1]
                if isinstance(last_response, BaseMessage):
                    return {"result": last_response.content}
                elif isinstance(last_response, dict) and "content" in last_response:
                    return {"result": last_response["content"]}
                else:
                    return {"result": str(last_response)}

    async def get_runnable(self):
        """
        Ghi đè để sử dụng medical graph chuyên dụng với trình điều hợp state (state adapter).
        Điều này giúp bridge giữa HouseholdState và SubgraphMedicalState trong khi vẫn giữ stream.
        """
        self._subgraph = build_graph(self.llm, self)
        
        # Chúng ta tạo một wrapper graph để chuyển đổi state
        from langgraph.graph import StateGraph, START, END
        from typing import TypedDict, Annotated, List
        import operator
        
        # Định nghĩa một state trung gian kết hợp cả hai
        class MedicalWrapperState(TypedDict, total=False):
            # Các trường từ HouseholdState (chúng ta chỉ cần các trường quan trọng)
            user_input: str
            messages: Annotated[List, operator.add]
            result: str
            # Các trường từ SubgraphMedicalState
            node_responses: Annotated[List, operator.add]
            state: HouseholdState
            retrieval_summary: dict
            health_report: str

        wrapper = StateGraph(MedicalWrapperState)
        
        async def transform_to_subgraph_state(state: MedicalWrapperState):
            # Chuyển đổi từ HouseholdState (được truyền vào wrapper) sang SubgraphMedicalState
            # Lưu ý: Khi được gọi từ graph cha, 'state' ở đây thực tế là một HouseholdState
            # nhưng vì HouseholdState giờ đã có __getitem__, nó tương thích với TypedDict.
            return {
                "node_responses": [],
                "retrieval_summary": {},
                "health_report": "",
                "state": state
            }
            
        def transform_from_subgraph_state(state: Any):
            # state ở đây sẽ là SubgraphMedicalState (hoặc dict tương ứng)
            # Chúng ta cần trích xuất kết quả cuối cùng
            node_responses = getattr(state, "node_responses", []) if not isinstance(state, dict) else state.get("node_responses", [])
            result_text = ""
            if node_responses:
                last_msg = node_responses[-1]
                result_text = getattr(last_msg, "content", str(last_msg)) if not isinstance(last_msg, dict) else last_msg.get("content", str(last_msg))
            
            return {"result": result_text}

        wrapper.add_node("transform_in", transform_to_subgraph_state)
        wrapper.add_node("medical_subgraph", self._subgraph)
        wrapper.add_node("transform_out", transform_from_subgraph_state)
        
        wrapper.add_edge(START, "transform_in")
        wrapper.add_edge("transform_in", "medical_subgraph")
        wrapper.add_edge("medical_subgraph", "transform_out")
        wrapper.add_edge("transform_out", END)
        
        return wrapper.compile()

    @log_agent_call(logger)
    async def arun(self, state: HouseholdState):
        """Asynchronously run Medical Agent with the user state.

        Args:
            state (HouseholdState): User's state.
        Returns:
            dict: Result from the Medical Agent.
        """
        self._subgraph = build_graph(self.llm, self)

        initial_state = SubgraphMedicalState(
            state=state,
            node_responses=[],
            retrieval_summary={},
            health_report=""
        )

        try:
            subgraph_result = await asyncio.wait_for(
                self._subgraph.ainvoke(
                    initial_state,
                ),
                timeout=180
            )
        except asyncio.TimeoutError:
            return {"result": "Hệ thống phản hồi quá chậm. Vui lòng thử lại sau."}

        if subgraph_result and "node_responses" in subgraph_result:
            node_responses = subgraph_result["node_responses"]
            if node_responses:
                last_response = node_responses[-1]
                if isinstance(last_response, BaseMessage):
                    return {"result": last_response.content}
                elif isinstance(last_response, dict) and "content" in last_response:
                    return {"result": last_response["content"]}
                else:
                    return {"result": str(last_response)}

        return {"result": "Không có phản hồi hợp lệ từ Medical Agent."}
