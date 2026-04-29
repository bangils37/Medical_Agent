import asyncio
import json
import threading
from abc import ABC
from importlib import import_module
from typing import List, Dict, Any

from langchain_core.prompts import PromptTemplate
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage, BaseMessage
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import create_react_agent
from langgraph.prebuilt.chat_agent_executor import AgentState


from backend.agents.subagent_runtime_cache import (
    get_llm_pair_bound,
    get_tools_for_agent,
    get_abilities_json,
    bind_tools_with_singleflight,
    create_react_agent_singleflight,
    llm_identity,
)
from backend.app.core.state import HouseholdState
from backend.app.dependencies import get_medical_workflow_service
from backend.config.version_loader import VersionConfig
from backend.services.dependencies import get_prompt_service
from backend.utils.enhanced_logging import log_agent_call, log_timing
from backend.utils.logging import get_logger
from backend.utils.timezone_utils import get_hanoi_now
from backend.utils.tool_util import TOOL_REGISTRY

logger = get_logger(__name__)

# Lớp CustomAgentState kế thừa AgentState và bổ sung state là HouseholdState
# Để hỗ trợ streaming tốt nhất, chúng ta sử dụng HouseholdState làm state chính
class CustomAgentState(HouseholdState):
    """Trạng thái tạm thời để tương thích ngược nếu cần thiết."""
    pass


# Lớp SubAgent dùng làm lớp cha cơ bản cho tất cả các agent
class SubAgent(ABC):
    """
    Lớp cơ bản cho mọi Agent. Cho phép sử dụng @add_tool để đăng ký tool trực tiếp vào class.
    """

    def _run_async(self, coro):
        """Chạy coroutine một cách an toàn từ ngữ cảnh đồng bộ (xử lý các vòng lặp sự kiện lồng nhau)."""
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            # No running loop
            return asyncio.run(coro)
        else:
            # Running inside an event loop: execute in a separate thread with a new loop
            result_container = {}
            exc = None

            def runner():
                nonlocal result_container, exc
                new_loop = asyncio.new_event_loop()
                try:
                    asyncio.set_event_loop(new_loop)
                    result_container["result"] = new_loop.run_until_complete(coro)
                except BaseException as e:
                    exc = e
                finally:
                    new_loop.close()

            t = threading.Thread(target=runner, daemon=True)
            t.start()
            t.join()
            if exc:
                raise exc
            return result_container.get("result")

    name: str
    include_in_graph: bool = False
    lang_format_type: str = "en"
    output_format_type: str = "vocalscript" #markdown, html cho ui; vocalscript cho voice
    present_format_type: str = "voice" #, voice

    # Common LLM parameters
    main_llm: str = "google:gemma-4-26b-a4b-it"
    backup_llm: str = "azure:gpt-4o"
    temperature: float = 1.0
    top_p: float = 0.3
    max_tokens: int = 512
    tool_choice: str = "auto"  # auto, required, none, function_name

    def __init__(self, name, llm: BaseChatModel = None, apply_system_prompt_to_agent: bool = False, version_config: VersionConfig=None):
        with log_timing(logger, f"subagent_init_{name}", extra_fields={
            'event': 'subagent_initialization',
            'agent_name': name,
            'apply_system_prompt': apply_system_prompt_to_agent,
            'has_version_config': version_config is not None
        }):
            self.name = name
            self.version_config = version_config


            if version_config:
                llm_cfg = version_config.get_llm_config(self.name, "agent")
                self.main_llm = llm_cfg.get("model", self.main_llm)
                self.backup_llm = llm_cfg.get("backup_models", [self.backup_llm])[0]
                self.temperature = llm_cfg.get("temperature", self.temperature)
                self.max_tokens = llm_cfg.get("max_tokens", self.max_tokens)

            if llm is None:
                llm = get_llm_pair_bound(
                    self.main_llm, self.backup_llm, self.temperature, self.top_p, self.max_tokens, streaming=True
                )
            self.llm = llm  # client đã có fallback


            # Lọc tools theo version_config nếu có
            allowed = None
            if self.version_config:
                allowed = self.version_config.get_agent_tools(self.name)
                if allowed is not None:
                    allowed = tuple(sorted(allowed))

            # Cache tools “gốc”
            raw_tools = get_tools_for_agent(self.name, self._version_key(), allowed, self.tools)
            self.tool_funtions = list(raw_tools)  # tạo bản list riêng (không mutate cache)

            self.tool_names = tuple(getattr(t, "name", repr(t)) for t in self.tool_funtions)
            logger.debug("Loaded tools for %s: %s", self.name, self.tool_names)

            self.abilities = get_abilities_json(self.name, self.tool_names)

            # ---------- React agent ----------
            self._bound_model = None 
            self._ensure_lock = asyncio.Lock()
            self.agent = None  # lazy, được build trong _ensure_agent()

    async def _ensure_agent(self, apply_system_prompt_to_agent: bool):
        """
        Khởi tạo self.agent lần đầu (lazy) bằng single-flight + cache cho create_react_agent.
        """
        if getattr(self, "agent", None) is not None:
            return

        async with self._ensure_lock:
            if getattr(self, "agent", None) is not None:
                return

            # 1) bind tools
            bound = await bind_tools_with_singleflight(self.llm, tuple(self.tool_funtions), self.tool_choice)
            self._bound_model = bound

            # 2) tạo react agent
            prompt_key = getattr(self, "prompt_key", None)
            if apply_system_prompt_to_agent:
                prompt_key = prompt_key or (getattr(self, "prompt_template", None) and "has_prompt") or None

            model_id = llm_identity(self.llm)
            # Use HouseholdState directly for better compatibility and streaming
            react_key = (
                self.name, model_id, self.tool_names,
                prompt_key, "HouseholdState"
            )

            def _factory():
                return create_react_agent(
                    model=bound,
                    tools=list(self.tool_funtions),
                    prompt=self.prompt_template if apply_system_prompt_to_agent else None,
                    name=self.name,
                    state_schema=HouseholdState,
                )

            self.agent = await create_react_agent_singleflight(react_key, _factory)

    async def get_runnable(self):
        """
        Trả về một đồ thị (graph) đã biên dịch đại diện cho agent này như một subgraph.
        Cấu trúc: START -> prepare -> agent -> finalize -> END
        Điều này cho phép streaming ở mức token từ LLM nội bộ lên đồ thị chính.
        """
        await self._ensure_agent(apply_system_prompt_to_agent=False)
        
        subgraph_builder = StateGraph(HouseholdState)
        
        # Node 1: Prepare messages (System prompt + User input)
        async def prepare_input(state: HouseholdState):
            system_msg = await self.prompt_template(state)
            
            # Prepare messages list
            new_messages = []
            
            # 1. Add system message
            if isinstance(system_msg, list):
                new_messages.extend(system_msg)
            else:
                new_messages.append(SystemMessage(content=system_msg))
                
            # 2. Add current user input
            new_messages.append(HumanMessage(content=state.user_input))
            
            return {"messages": new_messages}
            
        # Node 2: The actual React agent graph
        # Since self.agent is already a compiled graph using HouseholdState, 
        # we can add it directly as a node to enable subgraph streaming.
        subgraph_builder.add_node("prepare", prepare_input)
        subgraph_builder.add_node("agent", self.agent)
        
        # Node 3: Kết thúc (trích xuất kết quả để dễ dàng truy cập)
        def finalize_output(state: HouseholdState):
            last_msg = state.messages[-1] if state.messages else None
            return {"result": last_msg.content if last_msg else state.result}

        subgraph_builder.add_node("finalize", finalize_output)

        subgraph_builder.add_edge(START, "prepare")
        subgraph_builder.add_edge("prepare", "agent")
        subgraph_builder.add_edge("agent", "finalize")
        subgraph_builder.add_edge("finalize", END)
        
        return subgraph_builder.compile()

    def _version_key(self) -> str:
        return getattr(self.version_config, "version", "unknown")


    @classmethod
    def add_tool(cls, name: str, *, public: bool = False, description: str = None):
        def decorator(fn):
            fn.name = name
            if not hasattr(cls, "_direct_tools"):
                cls._direct_tools = []
            cls._direct_tools.append(fn)

            if public:
                TOOL_REGISTRY[name] = {
                    "callable": fn,
                    "public": True,
                    "mcp_keys": []
                }
            return fn
        return decorator

    async def build_default_params(self, household_state: HouseholdState) -> dict:
        current_date_str = get_hanoi_now().strftime('%A, %d/%m/%Y')
        current_time_str = get_hanoi_now().strftime('%H:%M:%S')
        current_datetime_str = get_hanoi_now().strftime('%Y-%m-%d %H:%M:%S')

        user_info = await self.build_user_information_prompt(household_state)

        params = {
            "current_date_str": current_date_str,
            "current_time_str": current_time_str,
            "current_datetime_str": current_datetime_str,
            "output_format": self.build_output_format_prompt(
                format_type=self.output_format_type,
                present_format_type=self.present_format_type
            ),
            "user_information": user_info,
            "present_output": self.build_present_output_prompt(self.present_format_type),
            "name": self.name,
            "user_input": (
                household_state.get('user_input') if isinstance(household_state.get('user_input'), str)
                else " ".join([it.get("text", "") for it in household_state.get('user_input') if isinstance(it, dict) and it.get("type") == "text"])
                if isinstance(household_state.get('user_input'), list) else str(household_state.get('user_input'))
            )
        }

        return params

    async def build_params(self, household_state: HouseholdState) -> dict:
        return await self.build_default_params(household_state)

    async def prompt_template(self, state: HouseholdState | dict, *args) -> str | list:
        if isinstance(state, dict):
            messages = state.get("messages", [])
            # In HouseholdState directly, we don't have nested 'state' usually
            # But we handle it for compatibility with old nodes
            household_state = state.get('state', state)
            if not isinstance(household_state, HouseholdState):
                # Try to construct from dict if possible, or just use as is
                pass
        else:
            messages = []
            household_state = state

        module_path = self.__class__.__module__
        system_template = get_prompt_service().get_prompt_by_name(module_path + f".system_prompt.{self.lang_format_type}")

        if system_template is None:
            system_template = get_prompt_service().get_prompt_by_path(__file__, f"system_prompt.{self.lang_format_type}")

        if system_template is None:
            system_template = "You are an AI assistant named {name}. Today is {current_date_str}, the time is {current_time_str}."

        params = await self.build_params(household_state)

        try:
            langchain_prompt_template = PromptTemplate.from_template(
                system_template.prompt if hasattr(system_template, "prompt") else system_template,
                template_format="jinja2"
            )

            valid_params = {
                k: v for k, v in params.items()
                if k in langchain_prompt_template.input_variables
            }

            formatted_template = langchain_prompt_template.format(**valid_params)
            return self.build_messages(household_state, messages, state, formatted_template)
        except Exception as e:
            logger.error(f"Error formatting prompt template for {self.__class__.__name__}: {e}")
            fallback_template = "You are an AI assistant named {name}. Today is {current_date_str}, the time is {current_time_str}."
            langchain_prompt_template = PromptTemplate.from_template(fallback_template)
            valid_params = {k: v for k, v in params.items() if k in langchain_prompt_template.input_variables}
            formatted_template = langchain_prompt_template.format(**valid_params)
            return self.build_messages(household_state, messages, state, formatted_template)

    def build_output_format_prompt(self, format_type: str = "vocalscript", present_format_type: str = "voice"):
        if format_type == "vocalscript" and present_format_type == "voice":
            template = get_prompt_service().get_prompt_by_path(__file__, f"output_format.vocalscript.{self.lang_format_type}")
            if template:
                return template.format()
            return "Format your response as a vocal script, optimized for speech output."
        elif present_format_type == "ui":
            if format_type in ["html", "markdown"]:
                template = get_prompt_service().get_prompt_by_path(__file__, f"output_format.{format_type}.{self.lang_format_type}")
                if template:
                    return template.format()
                return f"Format your response in {format_type.upper()} with proper styling."
            else:
                raise ValueError(f"For UI presentation, format must be html or markdown, got: {format_type}")
        else:
            raise ValueError(f"Unsupported presentation format: {present_format_type}. Must be 'voice' or 'ui'")

    def build_present_output_prompt(self, format_type: str = "ui"):
        if not format_type:
            raise NotImplementedError
        prompt_obj = get_prompt_service().get_prompt_by_path(__file__, f"present_output.{format_type}.{self.lang_format_type}")
        if prompt_obj is None:
            return f"Present your output for {format_type} interface."
        return prompt_obj.format()

    async def build_user_information_prompt(self, state: HouseholdState) -> str:
        anonymous_user = "The user is anonymous."
        medical_workflow_service = get_medical_workflow_service()
        current_app_user_id = state.get('current_app_user_id')
        try:
            current_member = await medical_workflow_service.get_user_data(app_user_id=current_app_user_id) if current_app_user_id else None
        except Exception as e:
            logger.error(f"Error fetching user data asynchronously: {e}")
            await asyncio.sleep(0.1)
            current_member = None

        if current_app_user_id and current_member:
            prompt_obj = get_prompt_service().get_prompt_by_path(__file__, f"user_information.valid.{self.lang_format_type}")
            if prompt_obj is None:
                return f"The user's name is {current_member.get('fullName')} and they are {current_member.get('age', 'Not known')} years old."
            template = prompt_obj
        else:
            prompt_obj = get_prompt_service().get_prompt_by_path(__file__, f"user_information.anonymous.{self.lang_format_type}")
            if prompt_obj is None:
                return anonymous_user
            return prompt_obj.format()
        try:
            return template.format(
                current_app_user_id=current_app_user_id,
                current_member_name=(current_member or {}).get('fullName'),
                current_member_age=(current_member or {}).get('age', 'Chưa biết' if self.lang_format_type == "vi" else "Not known"),
                current_member_preferences=json.dumps((current_member or {}).get('preferences', {}), ensure_ascii=False),
            )
        except Exception as e:
            logger.error(f"Error formatting user information template: {e}")
            if current_member:
                return f"The user's name is {current_member.get('name', 'Unknown')} ."
            return anonymous_user

    def tools(self) -> list:
        tools = []
        tools.extend(getattr(self.__class__, "_direct_tools", []))
        pkg = self.__class__.__module__.rsplit('.', 1)[0] + ".tools"
        for sub in ["public_tools"]:  
            try:
                mod = import_module(f"{pkg}.{sub}")
            except ModuleNotFoundError:
                continue
            varname = sub.upper()
            if hasattr(mod, varname):
                tbl = getattr(mod, varname)
                if isinstance(tbl, list):
                    tools.extend(tbl)
        return tools

    def _filter_tools_by_names(self, tools: list, allowed_tool_names: List[str]) -> list:
        filtered_tools = []
        for tool in tools:
            tool_name = getattr(tool, 'name', None)
            if tool_name and tool_name in allowed_tool_names:
                filtered_tools.append(tool)
            elif not tool_name:
                logger.warning(f"Tool without name found in {self.name}: {tool}")
        return filtered_tools

    def build_messages(self, household_state, messages, state, system_template):
        if isinstance(state, HouseholdState):
            return system_template
        if len(messages) >= 1 and isinstance(messages[0], SystemMessage):
            messages[0] = SystemMessage(system_template)
            return messages
        user_content = household_state.user_input
        return [
            SystemMessage(system_template),
            HumanMessage(content=user_content)
        ]

    @log_agent_call(logger)
    async def arun(self, state: HouseholdState):
        """Chạy agent một cách bất đồng bộ để tương thích ngược."""
        runnable = await self.get_runnable()
        response = await runnable.ainvoke(state)
        # Xử lý phản hồi hiện tại là HouseholdState
        if isinstance(response, dict):
            return {"result": response.get("result", "")}
        return {"result": response.result}


