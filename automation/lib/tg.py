"""Telegram Bot API helpers. Every piece of dynamic text is HTML-escaped."""

import html
import time
from typing import Any, Dict, List, Optional, Tuple

import requests

from lib import config

API = "https://api.telegram.org"
MAX_MESSAGE = 4000  # Telegram's hard limit is 4096; keep headroom for tags.


class Deadline:
    """Tracks the remaining time budget for the current webhook request."""

    def __init__(self, seconds: float):
        self.end = time.monotonic() + seconds

    def remaining(self) -> float:
        return self.end - time.monotonic()


def esc(text: Any) -> str:
    return html.escape(str(text if text is not None else ""), quote=False)


def _post(method: str, payload: Dict[str, Any], timeout: int = 15) -> Dict[str, Any]:
    try:
        resp = requests.post(f"{API}/bot{config.TELEGRAM_BOT_TOKEN}/{method}", json=payload, timeout=timeout)
        data = resp.json()
    except (requests.RequestException, ValueError) as exc:
        print(f"[telegram] {method} failed: {exc}")
        return {}
    if not data.get("ok"):
        print(f"[telegram] {method} error: {data.get('description')}")
    return data


def _split(text: str) -> List[str]:
    if len(text) <= MAX_MESSAGE:
        return [text]
    chunks: List[str] = []
    rest = text
    while len(rest) > MAX_MESSAGE:
        cut = rest.rfind("\n", 0, MAX_MESSAGE)
        if cut < MAX_MESSAGE // 2:
            cut = MAX_MESSAGE
        chunks.append(rest[:cut])
        rest = rest[cut:].lstrip("\n")
    if rest:
        chunks.append(rest)
    return chunks


def _button(label: str, data: str) -> dict:
    """A button that opens a link when its value is a URL, otherwise one that talks to the bot."""
    if data.startswith(("https://", "http://")):
        return {"text": label, "url": data}
    return {"text": label, "callback_data": data[:64]}


def send(chat_id: int, html_text: str, buttons: Optional[List[List[Tuple[str, str]]]] = None) -> Optional[int]:
    """Send an HTML message (caller escapes dynamic parts with `esc`).

    Long messages are split; buttons go on the last part. If Telegram rejects
    the HTML, the message is re-sent as plain text so nothing is silently lost.
    Returns the id of the last message sent.
    """
    parts = _split(html_text)
    message_id = None
    for idx, part in enumerate(parts):
        payload: Dict[str, Any] = {
            "chat_id": chat_id,
            "text": part,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }
        if buttons and idx == len(parts) - 1:
            payload["reply_markup"] = {
                "inline_keyboard": [[_button(label, data) for label, data in row] for row in buttons]
            }
        data = _post("sendMessage", payload)
        if not data.get("ok") and "parse" in str(data.get("description", "")).lower():
            payload.pop("parse_mode")
            payload["text"] = html.unescape(_strip_tags(part))
            data = _post("sendMessage", payload)
        message_id = (data.get("result") or {}).get("message_id", message_id)
    return message_id


def _strip_tags(text: str) -> str:
    import re

    return re.sub(r"</?(b|i|u|s|code|pre|a)(\s[^>]*)?>", "", text)


def typing(chat_id: int) -> None:
    _post("sendChatAction", {"chat_id": chat_id, "action": "typing"}, timeout=5)


def send_photo(chat_id: int, photo_url: str, caption: str,
               buttons: Optional[List[List[Tuple[str, str]]]] = None) -> bool:
    """Send a photo by URL (Telegram fetches it). Returns False if Telegram could not load it."""
    payload: Dict[str, Any] = {"chat_id": chat_id, "photo": photo_url, "caption": caption[:1000], "parse_mode": "HTML"}
    if buttons:
        payload["reply_markup"] = {
            "inline_keyboard": [[_button(label, data) for label, data in row] for row in buttons]
        }
    return bool(_post("sendPhoto", payload, timeout=20).get("ok"))


def answer_callback(callback_id: str, text: str = "") -> None:
    _post("answerCallbackQuery", {"callback_query_id": callback_id, "text": text[:190]}, timeout=8)


def download_file(file_id: str) -> Tuple[bytes, str]:
    meta = requests.get(
        f"{API}/bot{config.TELEGRAM_BOT_TOKEN}/getFile", params={"file_id": file_id}, timeout=15
    ).json()
    if not meta.get("ok"):
        raise RuntimeError(f"Telegram getFile failed: {meta.get('description')}")
    file_path = meta["result"]["file_path"]
    content = requests.get(f"{API}/file/bot{config.TELEGRAM_BOT_TOKEN}/{file_path}", timeout=30).content
    lower = file_path.lower()
    if lower.endswith((".oga", ".ogg", ".opus")):
        mime = "audio/ogg"
    elif lower.endswith(".mp3"):
        mime = "audio/mpeg"
    elif lower.endswith(".m4a"):
        mime = "audio/mp4"
    elif lower.endswith(".wav"):
        mime = "audio/wav"
    elif lower.endswith((".jpg", ".jpeg")):
        mime = "image/jpeg"
    elif lower.endswith(".png"):
        mime = "image/png"
    elif lower.endswith(".webp"):
        mime = "image/webp"
    elif lower.endswith(".pdf"):
        mime = "application/pdf"
    else:
        mime = "application/octet-stream"
    return content, mime
