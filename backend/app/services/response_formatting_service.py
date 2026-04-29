import re
from html import unescape


class ResponseFormattingService:
    @staticmethod
    def post_process(content: str, chat_type: str) -> str:
        """Post-process response content based on chat type."""
        if not content:
            return content

        if chat_type == "voice":
            if "<" in content and ">" in content:
                content = re.sub(r"<[^>]+>", "", content)
            content = unescape(content)
            content = re.sub(r"\*\*(.*?)\*\*", r"\1", content)
            content = re.sub(r"\*(.*?)\*", r"\1", content)
            content = re.sub(r"`(.*?)`", r"\1", content)
        elif chat_type == "text":
            content = unescape(content) if content else ""
        return content
