import re
import base64
import mimetypes
from html import unescape
from typing import List, Dict, Tuple
from urllib.parse import urlparse

import httpx

from backend.utils.enhanced_logging import log_timing


async def _image_url_to_data_url(raw_url: str, logger) -> Tuple[str, str]:
    """
    Download image from a URL or pass through if already a data URL, then
    return a tuple (data_url, mime_type).
    """
    if not raw_url:
        raise ValueError("Thiếu URL ảnh")

    # If already a data URL, do minimal validation and return
    if raw_url.startswith("data:image/") and ";base64," in raw_url:
        mime = raw_url.split(":", 1)[1].split(";", 1)[0]
        return raw_url, mime

    parsed = urlparse(raw_url)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("URL ảnh không hợp lệ (chỉ hỗ trợ http/https hoặc data URL)")

    # Guess mime from URL path as a fallback
    guessed_mime, _ = mimetypes.guess_type(parsed.path)

    timeout = httpx.Timeout(15.0, connect=10.0)
    headers = {"User-Agent": "JiniAgent/1.0"}
    max_size = 10 * 1024 * 1024  # 10 MB guard

    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True, headers=headers) as client:
        resp = await client.get(raw_url)
        resp.raise_for_status()

        content_type = resp.headers.get("content-type", "").split(";")[0].strip().lower()
        if not content_type.startswith("image/"):
            # If server didn't mark as image, still try to see if bytes are an image by extension
            if not (guessed_mime and guessed_mime.startswith("image/")):
                raise ValueError(f"Nội dung tại URL không phải ảnh (Content-Type: {content_type or 'unknown'})")

        content = resp.content
        if len(content) > max_size:
            raise ValueError("Ảnh quá lớn (vượt quá 10MB)")

        # Determine mime to use
        mime = content_type if content_type.startswith("image/") else (guessed_mime or "image/png")
        b64 = base64.b64encode(content).decode("utf-8")
        data_url = f"data:{mime};base64,{b64}"
        return data_url, mime


class MessageProcessorService:
    """
    Service to process inbound chat message content based on content_type and message payload.
    Returns a processed_content_list compatible with the session message format and extracted user_query
    for logging/observability.
    """

    @staticmethod
    async def process_message(current_message, chat_request, logger) -> List[Dict]:
        """
        Process the current message into a canonical list of content items.

        Args:
            current_message: Message object containing the user's current message (from unified messages list)
            chat_request: Pydantic model containing content_type and other metadata
            logger: logger instance for structured logs

        Returns:
            processed_content_list
        """
        content = current_message.content
        processed_content_list: List[Dict] = []

        # Convert content to a list of dicts for uniform processing
        content_items_to_process = []
        if isinstance(content, list):
            for item in content:
                if hasattr(item, "model_dump"):
                    content_items_to_process.append(item.model_dump(exclude_none=True))
                elif isinstance(item, dict):
                    content_items_to_process.append(item)
                else:
                    content_items_to_process.append({"type": "text", "text": str(item)})
        elif hasattr(content, "model_dump"):
            content_items_to_process.append(content.model_dump(exclude_none=True))
        elif isinstance(content, dict):
            content_items_to_process.append(content)
        elif isinstance(content, str):
            content_items_to_process.append({"type": "text", "text": content})
        elif content is not None:
            content_items_to_process.append({"type": "text", "text": str(content)})

        # Process content according to type
        with log_timing(logger, "process_content"):
            for message_dict in content_items_to_process:
                msg_type = message_dict.get("type", "text")
                
                if chat_request.content_type == "image" and msg_type == "image_url":
                    logger.info(
                        f"Đã nhận hình ảnh: {message_dict.get('image_url', {}).get('url', '')[:60]}..."
                    )
                    data_url = None
                    try:
                        if not message_dict.get("image_url"):
                            raise ValueError("Content type là image nhưng thiếu image_url")

                        raw_url = message_dict["image_url"].get("url") if isinstance(message_dict.get("image_url"), dict) else None
                        if not raw_url:
                            raise ValueError("Thiếu trường 'url' trong image_url")

                        data_url, mime = await _image_url_to_data_url(raw_url, logger)
                        logger.info(f"Đã chuyển đổi ảnh sang base64 ({mime}).")
                    except Exception as ex:
                        logger.error(f"Lỗi xử lý ảnh: {ex}")
                        processed_content_list.append({"type": "text", "text": f"[Lỗi xử lý ảnh] {ex}"})
                    
                    if message_dict.get("text"):
                        processed_content_list.append({"type": "text", "text": message_dict["text"]})

                    if data_url is not None:
                        processed_content_list.append({"type": "image_url", "image_url": {"url": data_url}})

                elif msg_type == "html":
                    if message_dict.get("html"):
                        clean_text = re.sub(r'<[^>]*>', ' ', message_dict["html"]) \
                            if isinstance(message_dict["html"], str) else ""
                        clean_text = unescape(clean_text)
                        clean_text = re.sub(r'\s+', ' ', clean_text).strip()
                        processed_content_list.append({"type": "text", "text": clean_text})
                        logger.info(f"Đã xử lý HTML thành text: {clean_text[:50]}...")
                    else:
                        logger.warning("Loại nội dung là html nhưng thiếu trường 'html'.")
                        processed_content_list.append({"type": "text", "text": "[Lỗi xử lý HTML: thiếu nội dung]"})

                elif msg_type == "text":
                    text_content = message_dict.get("text")
                    if text_content:
                        processed_content_list.append({"type": "text", "text": text_content})
                    else:
                        logger.warning("Loại nội dung là text nhưng thiếu trường 'text'.")

                else:
                    logger.warning(f"Loại nội dung không xác định hoặc thiếu dữ liệu: {msg_type}")
                    # If it's a simple dict without type but has text, treat as text
                    if "text" in message_dict:
                         processed_content_list.append({"type": "text", "text": message_dict["text"]})
                    else:
                        processed_content_list.append({"type": "text", "text": "[Nội dung không hỗ trợ hoặc bị lỗi]"})

        return processed_content_list
