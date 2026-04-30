""" Query Analysis Node for Medical Assistant Agent
"""

from backend.agents.medical_agent.graph.node_interface import MedicalAssistantNodeInterface
from backend.agents.medical_agent.graph.state import SubgraphMedicalState
from backend.agents.medical_agent.graph.node_register import register_node
from backend.agents.medical_agent.symptom_memory import SymptomMemory
from backend.services.prompt_management.prompt_service import PromptService
from backend.agents.decorators import get_registered_agents
from backend.config.constants import RETRIEVAL_API_URL
from backend.utils.enhanced_logging import get_logger, log_timing

from langchain_core.messages import HumanMessage, SystemMessage, BaseMessage, AIMessage
from langchain_core.prompts import PromptTemplate
from langgraph.prebuilt import ToolNode
from langchain_core.prompts import ChatPromptTemplate

from typing import Dict, Any, List, Callable, Union, Tuple

import requests

logger = get_logger(__name__)

# Try to import httpx for proper async HTTP; if not available we'll fallback to requests executed in a thread.
try:
    import httpx  # type: ignore
    _HAS_HTTPX = True
except Exception:
    _HAS_HTTPX = False

@register_node
class QueryAnalysisNode(MedicalAssistantNodeInterface):
    """Node that uses a Step-back Strategy to analyze the user's query.
    
    Attributes:
        name (str): The node's unique name.
        main_agent (MedicalAssistantAgent): The main medical assistant agent instance.
        llm (LLM): The language model used to generate the final response.
    """
    name = "QueryAnalysisNode"

    def __init__(self, version_config=None):
        """Initializes the QueryAnalysisNode by setting up the main agent and LLM."""
        agent_cls = get_registered_agents().get("medical_agent")
        if agent_cls:
            self.main_agent = agent_cls(name="medical_agent", version_config=version_config)
        else:
            raise ValueError("Medical Assistant Agent is not registered.")
        self.llm = self.main_agent.llm

    async def run(self, state: SubgraphMedicalState) -> Dict[str, Any]:
        """Run the query analysis node.

        Args:
            state (SubgraphMedicalState): The current subgraph execution state.
            
        Returns:
            Dict[str, Any]: A dictionary containing the AI message with the final response,
            and optionally an error message.
        """
        try:
            # Robustly get user_input from state
            state_obj = state.get("state", {})
            user_input = state_obj.get("user_input", "") if isinstance(state_obj, dict) else getattr(state_obj, "user_input", "")
            if isinstance(user_input, list) and len(user_input) > 0:
                first_item = user_input[0]
                if isinstance(first_item, dict):
                    question = first_item.get("text", "")
                else:
                    question = str(first_item)
            else:
                question = str(user_input)

            symptom_user_history = self._get_symptom_user_history(state) + '\n' + question
            retrieval_result_text = ""  # Qdrant removed
            retrieval_summary = {"status": "disabled", "reason": "qdrant_decommissioned"}
            
            prediction = await self._create_final_response(state, retrieval_result_text, symptom_user_history)
            
            # Store in symptom memory
            symptom_memory = SymptomMemory()
            # Robustly get messages from state
            messages = state_obj.get("messages", []) if isinstance(state_obj, dict) else getattr(state_obj, "messages", [])
            logger.info(f"[{self.name}] Úm ba la ra Messages from state: {messages}")
            symptom_memory.add_message("ai", messages[-1].content if len(messages) > 0 else "")
            symptom_memory.add_message("human", question)
            with log_timing(logger, f"{self.name}.save_to_file"):
                await symptom_memory.save_to_file_async()
            
            return {
                "node_responses": [prediction],
                "health_report": prediction.content,
                "retrieval_summary": retrieval_summary
            }

        except Exception as e:
            logger.error(f"[QueryAnalysisNode] Error during query analysis: {e}", exc_info=True)
            return {"node_name": self.name, "error": str(e)}
        
    async def _create_final_response(
        self, state: SubgraphMedicalState, retrieval_result: str, symptom_user_history: str = ""
    ) -> AIMessage:
        """Create the final response by combining retrieval results and symptom history.

        Args:
            state (SubgraphMedicalState): The current subgraph execution state.
            retrieval_result (str): The result from the retrieval node.
            symptom_user_history (str): The user's symptom history.
        
        Returns:
            AIMessage: The AI message containing the final response.
        """
        prompt_messages = await self._build_prompt(state, retrieval_result, symptom_user_history)
                
        # call llm.invoke; support both sync and async invocations
        if not self.llm:
            logger.error("[QueryAnalysisNode] LLM is not available on main_agent.")
            return AIMessage(content="LLM is not available.")
        
        with log_timing(logger, f"{self.name}.llm_invoke", event="llm_call"):
            response: BaseMessage = await self.llm.ainvoke(prompt_messages)
        
        if not isinstance(response, AIMessage):
            logger.warning("[QueryAnalysisNode] LLM response is not an AIMessage; converting.")
            response = AIMessage(content=str(response))
        
        return response


    
    def _get_symptom_user_history(self, state: SubgraphMedicalState) -> str:
        """Trả về lịch sử triệu chứng của người dùng từ SymptomMemory dưới dạng chuỗi.
        
        Chỉ lấy trường content trong symptom memory.
        
        Args:
            state (SubgraphMedicalState): The current subgraph execution state.
        
        Returns:
            str: Chuỗi lịch sử triệu chứng của người dùng.
        """
        
        symptom_memory = SymptomMemory()
        parsed_history = symptom_memory.get_parsed_history()
        
        if not parsed_history:
            logger.info(f"[{self.name}] No symptom history found.")
        else:
            logger.info(f"[{self.name}] Symptom history content: {parsed_history}")
        
        return parsed_history


    async def _build_prompt(self, state: SubgraphMedicalState, retrieval_result: str, symptom_user_history: str) -> List[BaseMessage]:
        """Build the prompt for the query analysis.

        Args:
            state (SubgraphMedicalState): The current subgraph execution state.
            retrieval_result (str): The text result from the retrieval node.
            symptom_user_history (str): The user's symptom history.

        Returns:
            List[BaseMessage]: A formatted prompt for the LLM.
        """
        params = await self.main_agent.build_params(state.get("state", {}))
        params["retrieval_result"] = retrieval_result
        params["symptom_user_history"] = symptom_user_history

        # Build the single prompt
        single_prompt_content = await self._render_prompt_template(
            "system_prompt", params, "system prompt"
        )
        messages = [HumanMessage(content=single_prompt_content)]

        return messages

    def _process_user_input(    # Don't need this function here, but keep for consistency
        self, user_input: Union[str, List[Dict[str, Any]]], params: Dict[str, Any]
    ) -> tuple[List[Dict[str, Any]], Dict[str, Any], str]:
        """Process user_input into multimodal content and update params with user_question.

        Args:
            user_input (Union[str, List[Dict[str, Any]]]): The raw user input.
            params (Dict[str, Any]): Parameters for prompt templates.

        Returns:
            Tuple[
                List[Dict[str, Any]],  # multimodal content for HumanMessage
                Dict[str, Any],        # updated params with user_question
                str                    # original question text
            ]
        """
        human_message_content: List[Dict[str, Any]] = []
        original_question = ""

        if isinstance(user_input, str):
            human_message_content.append({"type": "text", "text": user_input})
            params["user_question"] = user_input
            original_question = user_input
        elif isinstance(user_input, list):
            text_parts = []
            for item in user_input:
                if not isinstance(item, dict):
                    continue
                if item.get("type") == "text":
                    text_val = item.get("text", "")
                    human_message_content.append({"type": "text", "text": text_val})
                    text_parts.append(text_val)
                elif item.get("type") == "image_url":
                    image_url_data = item.get("image_url", {})
                    human_message_content.append(
                        {"type": "image_url", "image_url": {"url": image_url_data.get("url", "")}}
                    )
            params["user_question"] = " ".join(text_parts)
            original_question = params["user_question"]

        return human_message_content, params, original_question
        
    async def _render_prompt_template(
        self,
        opik_template_name: str,
        params: Dict[str, Any],
        fallback_label: str
    ) -> str:
        """Render a Jinja2 template with given params, fallback to raw template if error.

        Args:
            opik_template_name: The name of the prompt template to retrieve.
            params (dict): Parameters to fill into the template.
            fallback_label (str): Label for logging when fallback occurs.

        Returns:
            str: Rendered prompt string.
        """
        module_path = self.__class__.__module__
        template_key = f"{module_path}.{opik_template_name}.{self.main_agent.lang_format_type}"
        logger.info(f"[QueryAnalysisNode] Looking for template with key: {template_key}")
        template_obj = await PromptService().get_prompt_by_name_async(template_key)
        
        if not template_obj:
            logger.warning(f"[QueryAnalysisNode] No template found for key: {template_key}")
            return f"Missing template for {fallback_label}"

        try:
            lc_template = PromptTemplate.from_template(
                template_obj.prompt, template_format="jinja2"
            )
            valid_params = {
                k: v for k, v in params.items()
                if k in lc_template.input_variables
            }
            # format is sync but it's CPU bound and usually small
            with log_timing(logger, f"{self.name}.format_template", event="template_rendering"):
                return lc_template.format(**valid_params)
        except Exception as e:
            logger.error(f"[QueryAnalysisNode] Error formatting {fallback_label}: {e}", exc_info=True)
            logger.warning(f"[QueryAnalysisNode] Falling back to raw {fallback_label} template.")
            return template_obj.prompt