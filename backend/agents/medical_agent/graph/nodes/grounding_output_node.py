"""GroundingOutputNode: Final node to generate the response using LLM and retrieval results.
"""

from backend.agents.decorators import get_registered_agents
from backend.agents.medical_agent.graph.node_interface import MedicalAssistantNodeInterface
from backend.agents.medical_agent.graph.state import SubgraphMedicalState
from backend.agents.medical_agent.graph.node_register import register_node
from backend.services.prompt_management.prompt_service import PromptService
from backend.utils.logging import get_logger

from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, BaseMessage
from langchain_core.prompts import PromptTemplate
from langchain_core.prompts import ChatPromptTemplate

from typing import Dict, Any, List, Union
import datetime
import asyncio

logger = get_logger(__name__)


@register_node
class GroundingOutputNode(MedicalAssistantNodeInterface):
    name = "GroundingOutputNode"

    def __init__(self):
        agent = get_registered_agents().get("medical_agent")(name="medical_agent")
        if agent:
            self.main_agent = agent
        else:
            raise ValueError("Medical Assistant Agent is not registered.")
        self.llm = getattr(self.main_agent, "llm", None)

    async def run(self, state: SubgraphMedicalState) -> Dict[str, Any]:
        """Run the grounding output node to generate the final response.
        
        Args:
            state (SubgraphMedicalState): The current subgraph execution state.
        
        Returns:
            Dict[str, Any]: A dictionary containing the AI message with the final response,
            and optionally an error message.
        """
        try:
            retrieval_result = self._retrieval_result(state)
            final_response = await self._create_final_response(state, retrieval_result)
            return {"node_responses": [AIMessage(content=final_response)]}
        except Exception as e:
            logger.error(f"[GroundingOutputNode] Error during processing: {e}", exc_info=True)
            return {"node_responses": [AIMessage(content=f"Error during processing: {str(e)}")]}

    def _retrieval_result(self, state: SubgraphMedicalState) -> str:
        """Return content from last node response safely."""
        responses = state.get("node_responses", [])
        if not responses:
            logger.warning("[GroundingOutputNode] No responses from previous nodes.")
            return "No responses from previous nodes."

        content = getattr(responses[-1], "content", None)

        if content:
            return content
        # fallback
        return "No valid content from retrieval nodes."

    async def _create_final_response(self, state: SubgraphMedicalState, retrieval_result: str) -> str:
        """Create the final response using the LLM and the retrieval result."""
        prompt_messages = await self._build_prompt(state, retrieval_result)

        # call llm.invoke; support both sync and async invocations
        if not self.llm:
            logger.error("[GroundingOutputNode] LLM is not available on main_agent.")
            return "LLM is not available."

        response = await self.llm.ainvoke(prompt_messages)

        return response.content if response else "Unable to generate a response."

    async def _build_prompt(self, state: SubgraphMedicalState, retrieval_result: str) -> List[BaseMessage]:
        """Build the prompt for grounding output. Supports multimodal user_input (str or list of dicts).
        
        Args:
            state (SubgraphMedicalState): The current subgraph execution state.
            retrieval_result (str): The text result from the retrieval node.
        
        Returns:
            List[BaseMessage]: A list of messages forming the prompt for the LLM.
        """
        params = await self.main_agent.build_params(state.get("state", {}))

        # system prompt
        system_prompt = await self._render_prompt_template("system_prompt", params, "system prompt")
        messages: List[BaseMessage] = []
        messages.append(SystemMessage(content=system_prompt))
        
        user_input: Union[str, List[Dict[str, Any]]] = getattr(state.get("state", {}), "user_input", "")
        human_message_content, params, original_question = self._process_user_input(
            user_input, params
        )

        # if we have any multimodal human content, add it as a HumanMessage
        if human_message_content:
            messages.append(HumanMessage(content=human_message_content))

        # add retrieval_result and original question into params for conversation_context rendering
        conversation_params = {**(params or {}), "retrieval_result": retrieval_result, "question": original_question}

        # render conversation_context (fallback to raw if template missing/error)
        conversation_context = await self._render_prompt_template("conversation_context", conversation_params, "conversation context")

        # append conversation_context as a HumanMessage (keeps backward compatibility with original code)
        messages.append(HumanMessage(content=conversation_context))

        return messages
    
    def _process_user_input(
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
        logger.info(f"[GroundingOutputNode] Looking for template with key: {template_key}")
        template_obj = await PromptService().get_prompt_by_name_async(template_key)
        
        if not template_obj:
            logger.warning(f"[GroundingOutputNode] No template found for key: {template_key}")
            return f"Missing template for {fallback_label}"

        try:
            lc_template = PromptTemplate.from_template(
                template_obj.prompt, template_format="jinja2"
            )
            valid_params = {
                k: v for k, v in params.items()
                if k in lc_template.input_variables
            }
            return lc_template.format(**valid_params)
        except Exception as e:
            logger.error(f"[GroundingOutputNode] Error formatting {fallback_label}: {e}", exc_info=True)
            logger.warning(f"[GroundingOutputNode] Falling back to raw {fallback_label} template.")
            return template_obj.prompt
