# src/app/pipeline/utils.py
from typing import Dict, Any

def flatten_metadata(metadata: Dict[str, Any], prefix: str = "") -> Dict[str, Any]:
    """
    Flattens nested dictionary metadata for Qdrant payload compatibility.
    """
    flat_meta = {}
    for key, value in metadata.items():
        new_key = f"{prefix}{key}" if prefix else key
        if isinstance(value, dict):
            flat_meta.update(flatten_metadata(value, prefix=f"{new_key}_"))
        else:
            flat_meta[new_key] = value
    return flat_meta
