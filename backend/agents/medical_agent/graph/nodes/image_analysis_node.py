""" Node that analyze medical images to a report.
"""

from backend.agents.medical_agent.graph.node_interface import MedicalAssistantNodeInterface
from backend.agents.medical_agent.graph.state import SubgraphMedicalState
from backend.agents.medical_agent.graph.node_register import register_node
from backend.agents.medical_agent.symptom_memory import SymptomMemory
from backend.services.prompt_management.prompt_service import PromptService
from backend.agents.decorators import get_registered_agents
from backend.utils.logging import get_logger

from langchain_core.messages import HumanMessage, SystemMessage, BaseMessage
from langchain_core.prompts import PromptTemplate
from langgraph.prebuilt import ToolNode
from langchain_core.prompts import ChatPromptTemplate

from typing import Dict, Any, List, Callable, Union

logger = get_logger(__name__)

@register_node
class ImageAnalysisNode(MedicalAssistantNodeInterface):
    """ Node that analyze medical images to a report.
    
    Attributes:
        name (str): The node's unique name.
        main_agent (MedicalAssistantAgent): The main medical assistant agent instance.
        llm (LLM): The language model used to generate the final response.
    """
    name = "ImageAnalysisNode"

    def __init__(self):
        """Initialize the ImageAnalysisNode."""
        agent = get_registered_agents().get("medical_agent")(name="medical_agent")
        if agent:
            self.main_agent = agent
        else:
            raise ValueError("Medical Assistant Agent is not registered.")
        self.llm = self.main_agent.llm

    async def run(self, state: SubgraphMedicalState) -> Dict[str, Any]:
        """ Run the image analysis node.

        Args:
            state (SubgraphMedicalState): The current subgraph execution state.
            
        Returns:
            Dict[str, Any]: A dictionary containing the AI message with the final response,
            and optionally an error message.
        """
        try:
            prompt_messages = await self._build_prompt(state)
            response: BaseMessage = await self.llm.ainvoke(prompt_messages)
            
            # Store in symptom memory
            symptom_memory = SymptomMemory()
            symptom_memory.add_message("human", prompt_messages[0].content) # Lấy content của thằng system prompt
            symptom_memory.add_message("ai", response.content)
            await symptom_memory.save_to_file_async()

            return {"node_responses": [response]}

        except Exception as e:
            logger.error(f"[ImageAnalysisNode] Error during query analysis: {e}", exc_info=True)
            return {"node_name": self.name, "error": str(e)}

    async def _build_prompt(self, state: SubgraphMedicalState) -> List[BaseMessage]:
        """ Build the prompt messages for the LLM.

        Args:
            state (SubgraphMedicalState): The current subgraph execution state.

        Returns:
            List[BaseMessage]: A formatted prompt for the LLM.
        """
        params = await self.main_agent.build_params(state.get("state", {}))
        
        # Build the system prompt
        system_prompt_content = await self._render_prompt_template(
            "system_prompt", params, "system prompt"
        )
        messages = [SystemMessage(content=system_prompt_content)]

        # Build the user message content (multimodal)
        user_input = getattr(state.get("state", {}), "user_input", "")
        human_message_content = self._get_image_user_input(user_input)

        # Add the human message with multimodal content
        if human_message_content:
            messages.append(HumanMessage(content=human_message_content))
            
        return messages
    
    def _get_image_user_input(
        self, user_input: Union[str, List[Dict[str, Any]]]
    ) -> List[Dict[str, Any]]:
        """Process the user input to extract image URLs.

        Args:
            user_input (Union[str, List[Dict[str, Any]]]): The raw user input.

        Returns:
            List[Dict[str, Any]],  # multimodal content for HumanMessage
        """
        human_message_content: List[Dict[str, Any]] = []

        if isinstance(user_input, list):
            for item in user_input:
                if not isinstance(item, dict):
                    continue
                if item.get("type") == "image_url":
                    image_url_data = item.get("image_url", {})
                    human_message_content.append(
                        {"type": "image_url", "image_url": {"url": image_url_data.get("url", "")}}
                    )
        else:
            raise ValueError("user_input must be a list of content items.")

        return human_message_content
        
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
        logger.info(f"[ImageAnalysisNode] Looking for template with key: {template_key}")
        template_obj = await PromptService().get_prompt_by_name_async(template_key)
        
        if not template_obj:
            logger.warning(f"[ImageAnalysisNode] No template found for key: {template_key}")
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
            logger.error(f"[ImageAnalysisNode] Error formatting {fallback_label}: {e}", exc_info=True)
            logger.warning(f"[ImageAnalysisNode] Falling back to raw {fallback_label} template.")
            return template_obj.prompt