def deduplicate_list_of_dicts(items: list, key_field: str) -> list:
    """
    Deduplicates a list of dictionaries based on a specific key field, preserving order.
    """
    seen = set()
    deduped = []
    
    for item in items:
        val = item.get(key_field)
        if val is not None:
            norm_val = str(val).lower().strip()
            if norm_val not in seen:
                seen.add(norm_val)
                deduped.append(item)
        else:
            deduped.append(item)
            
    return deduped
