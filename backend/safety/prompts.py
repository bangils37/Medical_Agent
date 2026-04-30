import json
import re
from typing import Dict, Any

from backend.config.version_loader import load_version_config
from backend.services.dependencies import get_llm_service, get_prompt_service
from backend.utils.logging import get_logger

logger = get_logger(__name__)

def _normalize_user_input_for_safety(user_input) -> str:
    """Convert multimodal user_input (str | list[Dict] | dict) into a compact string."""
    try:
        if isinstance(user_input, str):
            return user_input
        if isinstance(user_input, list):
            parts = []
            for item in user_input:
                if isinstance(item, dict):
                    t = item.get("type")
                    if t == "text" and item.get("text"):
                        parts.append(item["text"])
                    elif t == "image_url":
                        parts.append("[image]")
                    elif t == "audio" or item.get("audio_data"):
                        parts.append("[audio]")
            return (" ".join(parts)).strip() or "[non-text content]"
        if isinstance(user_input, dict):
            t = user_input.get("type")
            if t == "text":
                return user_input.get("text", "")
            if t == "image_url":
                return "[image]"
            if t == "audio" or user_input.get("audio_data"):
                return "[audio]"
            return str(user_input)
        return str(user_input)
    except Exception:
        return "[unavailable]"


def _normalize_llm_output(content) -> str:
    """Normalize LLM outputs into a string for safety parsing."""
    try:
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts = []
            for item in content:
                if isinstance(item, str):
                    parts.append(item)
                elif isinstance(item, dict):
                    if "text" in item:
                        parts.append(str(item["text"]))
                    elif "content" in item:
                        parts.append(str(item["content"]))
                    elif "thinking" in item:
                        # Optionally include thinking in normalization if needed for safety
                        parts.append(str(item["thinking"]))
                    else:
                        parts.append(str(item))
                else:
                    parts.append(str(item))
            return " ".join(parts).strip()
        if isinstance(content, dict):
            if "text" in content:
                return str(content["text"])
            if "content" in content:
                return str(content["content"])
            return str(content)
        return str(content) if content is not None else ""
    except Exception:
        return ""


async def safety_intent(version: str, user_input, intents: str, chat_history = None) -> Dict[str, Any]:
    chat_history = "\nChat history:\n```\n" + chat_history + "\n```" if chat_history is not None else ""
    normalized_user_input = _normalize_user_input_for_safety(user_input)

    version_config = load_version_config(version)
    # Get safety_detector specific LLM configuration with backup models
    safety_detector_config = version_config.get_llm_config("safety_detector", "service")
    main_model = safety_detector_config.get("model", "google:gemma-4-26b-a4b-it")
    backup_models = safety_detector_config.get("backup_models", ["gpt-5-nano", "gpt-4o"])
    temperature = safety_detector_config.get("temperature", 0.1)
    max_tokens = safety_detector_config.get("max_tokens", 200)

    # Create LLM client with fallbacks for safety_detector
    llm_service = get_llm_service(version)
    
    def _get_client_for_model(model_name: str):
        if ":" in model_name:
            return llm_service.get_client2(model_name, temperature=temperature, max_tokens=max_tokens)
        if model_name == "gpt-5-nano":
            return llm_service.get_client2(f"azure_gpt5:{model_name}", temperature=temperature, max_tokens=max_tokens)
        return llm_service.get_client2(f"azure:{model_name}", temperature=temperature, max_tokens=max_tokens)

    safety_llm = _get_client_for_model(main_model)

    # Add backup models as fallbacks
    if backup_models:
        fallback_clients = []
        for backup_model in backup_models:
            try:
                fallback_client = _get_client_for_model(backup_model)
                fallback_clients.append(fallback_client)
            except Exception as e:
                logger.warning(f"Failed to create fallback client for {backup_model}: {e}")


        if fallback_clients:
            safety_llm = safety_llm.with_fallbacks(fallback_clients)


    resp = await safety_llm.ainvoke([{
        "role": "user",
        "content": get_prompt_service().get_prompt_by_path(__file__, "medical_agent_testing").format(chat_history=chat_history, user_input=normalized_user_input, intents=intents),
    }])

    # Normalize output in case the model returns list or dict responses
    out = _normalize_llm_output(resp.content)
    out_for_logging = out.replace("\n", " ")

    logger.info(out_for_logging)

    # Use a more robust way to extract JSON
    data = None
    
    # 1. Try to find json block
    json_match = re.search(r"```json\s*(.*?)\s*```", out, re.DOTALL)
    if json_match:
        try:
            data = json.loads(json_match.group(1))
        except json.JSONDecodeError:
            pass

    # 2. Try to find the first '{' and last '}'
    if not data:
        try:
            start_idx = out.find('{')
            end_idx = out.rfind('}')
            if start_idx != -1 and end_idx != -1:
                json_str = out[start_idx:end_idx+1]
                data = json.loads(json_str)
        except (json.JSONDecodeError, ValueError):
            pass

    # 3. Last resort fallback
    if not data:
        logger.info(f"Failed to parse JSON from output: {out}")
        data = {"safe": False, "reason": "Could not parse safety output", "intents": ["orchestrate_agent"]}

    if "intents" in data:
        if data["intents"] and len(data["intents"]) >= 2:
            data["intent"] = "orchestrate_agent"
            data["reason"] = ",".join(data["intents"])
        elif data["intents"] and len(data["intents"]) == 1:
            data["intent"] = data["intents"][0]
        else:
            data["intent"] = "orchestrate_agent"

    return data
