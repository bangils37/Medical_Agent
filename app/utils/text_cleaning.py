import re
import unicodedata

def clean_clinical_text(text: str) -> str:
    """
    Cleans raw clinical input text by normalizing unicode characters, stripping
    redundant whitespace, and removing special control characters.
    """
    if not text:
        return ""
        
    # Normalize unicode encoding (NFKC)
    text = unicodedata.normalize("NFKC", text)
    
    # Replace newlines, tabs, and carriage returns with spaces
    text = re.sub(r"[\r\n\t]+", " ", text)
    
    # Replace multiple spaces with a single space
    text = re.sub(r"\s+", " ", text)
    
    return text.strip()
