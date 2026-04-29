from typing import Dict, List

from backend.app.core.graph.builder import get_graph
from backend.config.version_loader import get_available_versions
from backend.utils.enhanced_logging import get_logger, log_timing

logger = get_logger(__name__)


# Valid chat types and their format mapping centralized here
VALID_CHAT_TYPES: List[str] = ["text", "voice"]

CHAT_TYPE_FORMAT_MAPPING: Dict[str, Dict[str, str]] = {
    "text": {
        "present_format_type": "ui",
        "output_format_type": "html",
        "lang_format_type": "vi",
    },
    "voice": {
        "present_format_type": "voice",
        "output_format_type": "vocalscript",
        "lang_format_type": "vi",
    },
}


def validate_version(version: str) -> str:
    """Validate and return the version, falling back to v1 if invalid."""
    available_versions = get_available_versions()
    if version not in available_versions:
        logger.warning(
            f"Invalid version '{version}', falling back to 'v1'. Available: {available_versions}"
        )
        return "v1"
    return version


async def validate_version_async(version: str) -> str:
    """Async version of validate_version."""
    from backend.config.version_loader import get_available_versions_async
    available_versions = await get_available_versions_async()
    if version not in available_versions:
        logger.warning(
            f"Invalid version '{version}', falling back to 'v1'. Available: {available_versions}"
        )
        return "v1"
    return version


def validate_chat_type(chat_type: str) -> str:
    """Validate and return the chat type, falling back to text if invalid."""
    if chat_type not in VALID_CHAT_TYPES:
        logger.warning(
            f"Invalid chat type '{chat_type}', falling back to 'text'. Valid types: {VALID_CHAT_TYPES}"
        )
        return "text"
    return chat_type


def get_format_config(chat_type: str) -> Dict[str, str]:
    """Get the format configuration for a given chat type."""
    return CHAT_TYPE_FORMAT_MAPPING.get(chat_type, CHAT_TYPE_FORMAT_MAPPING["text"])


async def get_configured_graph_async(version: str, chat_type: str):
    """
    Async version of get_configured_graph.
    """
    from backend.app.core.graph.builder import get_graph_async
    with log_timing(logger, "get_graph_call", extra_fields={
        'event': 'get_configured_graph', 
        'version': version, 
        'chat_type': chat_type
    }):
        graph = await get_graph_async(version=version, chat_type=chat_type)
    return graph


async def preload_graph(versions: List[str]):
    for version in versions:
        for chat_type in VALID_CHAT_TYPES:
            logger.info(f"Preloading graph for version '{version}' and chat type '{chat_type}'")
            try:
                await get_configured_graph_async(version, chat_type)
                logger.info(f"Successfully preloaded graph for version '{version}' and chat type '{chat_type}'")
            except Exception as e:
                logger.error(f"Failed to preload graph for version '{version}' and chat type '{chat_type}': {e}")

