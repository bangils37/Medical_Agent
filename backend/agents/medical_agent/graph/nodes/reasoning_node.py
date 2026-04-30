"""ReasoningNode: Make the decision to find more information or provide the final answer.
"""

from backend.agents.decorators import get_registered_agents
from backend.agents.medical_agent.graph.node_interface import MedicalAssistantNodeInterface
from backend.agents.medical_agent.graph.state import SubgraphMedicalState
from backend.agents.medical_agent.graph.node_register import register_node
from backend.agents.medical_agent.symptom_memory import SymptomMemory
from backend.services.prompt_management.prompt_service import PromptService
from backend.utils.enhanced_logging import get_logger, log_timing

from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, BaseMessage, ToolMessage
from langchain_core.prompts import PromptTemplate
from langchain_core.prompts import ChatPromptTemplate
from langgraph.prebuilt import ToolNode

from typing import Dict, Any, List, Union
import datetime
import asyncio

logger = get_logger(__name__)


@register_node
class ReasoningNode(MedicalAssistantNodeInterface):
    name = "ReasoningNode"

    def __init__(self, version_config=None):
        agent_cls = get_registered_agents().get("medical_agent")
        if agent_cls:
            # Pass version_config to the agent so it can load correct LLM settings
            self.main_agent = agent_cls(name="medical_agent", version_config=version_config)
        else:
            raise ValueError("Medical Assistant Agent is not registered.")
        self.llm = getattr(self.main_agent, "llm", None)

    async def build_prompt(self, state: SubgraphMedicalState) -> List[BaseMessage]:
        """Xây dựng prompt từ state mà không gọi LLM."""
        symptom_history = self._get_symptom_user_history(state)
        health_report = self._get_health_report(state)
        return await self._build_prompt(state, symptom_history, health_report)

    async def run(self, state: SubgraphMedicalState) -> Any:
        """
        Ghi đè phương thức run để hỗ trợ streaming tokens.
        Sử dụng yield để trả về từng chunk cho LangGraph.
        """
        try:
            prompt = await self.build_prompt(state)
            collected_chunks = []
            
            from langchain_core.messages import AIMessageChunk
            
            async for chunk in self.llm.astream(prompt):
                # Vì vậy ta chỉ yield message chunk trực tiếp nếu muốn LangGraph tự xử lý
                yield chunk
                
                # Trích xuất văn bản an toàn từ chunk
                content = getattr(chunk, 'content', "")
                if isinstance(content, str):
                    collected_chunks.append(content)
                elif isinstance(content, list):
                    for part in content:
                        if isinstance(part, str):
                            collected_chunks.append(part)
                        elif isinstance(part, dict) and "text" in part:
                            collected_chunks.append(str(part.get("text", "")))
                elif content:
                    collected_chunks.append(str(content))
            
            # Kết thúc node, ta trả về kết quả cuối cùng để lưu vào state
            full_content = "".join(collected_chunks)
            from langchain_core.messages import AIMessage
            yield {"node_responses": [AIMessage(content=full_content)]}
            
        except Exception as e:
            logger.error(f"[{self.name}] Error during execution: {e}", exc_info=True)
            yield {"node_name": self.name, "error": str(e)}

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
    
    def _get_health_report(self, state: SubgraphMedicalState) -> str:
        """Trả về health_report từ state nếu có, hoặc chuỗi rỗng nếu không có.
        
        Args:
            state (SubgraphMedicalState): The current subgraph execution state.

        Returns:
            str: Health report content or an empty string if not found.
        """
        health_report = state.get("health_report", "")
        if not health_report:
            logger.info(f"[{self.name}] No health report found in state.")
        else:
            logger.info(f"[{self.name}] Health report content: {health_report}")
        
        return health_report

    async def _build_prompt(self, state: SubgraphMedicalState, symptom_user_history: str, health_report: str) -> List[BaseMessage]:
        """Build the prompt for reasoning output.
        
        Args:
            state (SubgraphMedicalState): The current subgraph execution state.
            symptom_user_history (str): The user's symptom history.
            health_report (str): The health report content.
        
        Returns:
            List[BaseMessage]: A list of messages forming the prompt for the LLM.
        """
        params = await self.main_agent.build_params(state.get("state", {}))
        params["search_results"] = health_report
        params["category"] = "medical"  # Default category for reasoning
        
        # render system_prompt
        content = await self._render_prompt_template("system_prompt", params, "system prompt")
        
        return [HumanMessage(content=content)]
    
    def _process_user_input(    # Don't need this function here, but keep for consistency
        self, user_input: Union[str, List[Dict[str, Any]]], params: Dict[str, Any]
    ) -> tuple[List[Dict[str, Any]], Dict[str, Any], str]:
        """Process user_input into multimodal content, update params with user_question,
        and return the original question string.

        Args:
            user_input (Union[str, List[Dict[str, Any]]]): The raw user input.
            params (Dict[str, Any]): Parameters passed to prompt templates.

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
                itype = item.get("type")
                if itype == "text":
                    text_val = item.get("text", "")
                    human_message_content.append({"type": "text", "text": text_val})
                    text_parts.append(text_val)
                elif itype == "image_url":
                    image_url_data = item.get("image_url", {})
                    human_message_content.append(
                        {
                            "type": "image_url",
                            "image_url": {"url": image_url_data.get("url", "")},
                        }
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
        logger.info(f"[ReasoningNode] Looking for template with key: {template_key}")
        template_obj = await PromptService().get_prompt_by_name_async(template_key)
        
        if not template_obj:
            logger.warning(f"[ReasoningNode] No template found for key: {template_key}")
            return f"Missing template for {fallback_label}"

        try:
            lc_template = PromptTemplate.from_template(
                template_obj.prompt, template_format="jinja2"
            )
            valid_params = {
                k: v for k, v in params.items()
                if k in lc_template.input_variables
            }
            with log_timing(logger, f"{self.name}.format_template", event="template_rendering"):
                return lc_template.format(**valid_params)
        except Exception as e:
            logger.error(f"[ReasoningNode] Error formatting {fallback_label}: {e}", exc_info=True)
            logger.warning(f"[ReasoningNode] Falling back to raw {fallback_label} template.")
            return template_obj.prompt
