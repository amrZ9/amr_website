"""Files Amr sends to Mr. Blog to keep with an idea: what the file is, and which idea he means."""

import mimetypes
import re
from typing import Any, Dict, List, Optional

# "upload this under the Dune idea", "save that pdf to MBA", "put the photo in the current one"
_UPLOAD_RE = re.compile(
    r"\b(upload|save|add|put|attach|store|keep|file)\b.{0,30}?"
    r"\b(this|that|these|it|them|file|files|photo|photos|pic|picture|image|screenshot|pdf|doc|document|video|audio)\b",
    re.IGNORECASE | re.DOTALL,
)
_CURRENT_RE = re.compile(r"\b(current|this (idea|topic|conversation|one)|our (idea|topic|conversation)|same (idea|topic|one))\b",
                         re.IGNORECASE)
_STOP = {
    "upload", "uploads", "save", "add", "put", "attach", "store", "keep", "this", "that", "these", "file", "files",
    "photo", "photos", "pic", "picture", "image", "screenshot", "pdf", "doc", "document", "video", "audio",
    "under", "the", "idea", "ideas", "into", "inside", "please", "hey", "for", "and", "draft", "drafts", "page",
    "notion", "with", "from", "about", "blog", "one", "topic", "post", "too", "also", "here", "there", "can",
    "you", "mr", "its", "them", "then", "folder", "section", "called", "named", "titled",
}
RECENT_FILE_SECONDS = 15 * 60
MAX_BYTES = 20 * 1024 * 1024  # Telegram lets bots download files up to 20 MB


def wants_upload(text: str) -> bool:
    return bool(text and _UPLOAD_RE.search(text))


def describe(msg: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """The file in a Telegram message, or None."""
    if not msg:
        return None
    if msg.get("photo"):
        photo = msg["photo"][-1]
        return {"kind": "photo", "file_id": photo["file_id"], "name": "photo.jpg", "mime": "image/jpeg",
                "size": int(photo.get("file_size") or 0)}
    for key, default_name, default_mime in (
        ("document", "file", "application/octet-stream"),
        ("video", "video.mp4", "video/mp4"),
        ("audio", "audio.mp3", "audio/mpeg"),
        ("animation", "animation.mp4", "video/mp4"),
        ("video_note", "video-note.mp4", "video/mp4"),
        ("voice", "voice-note.ogg", "audio/ogg"),
    ):
        obj = msg.get(key)
        if obj:
            name = str(obj.get("file_name") or default_name)
            mime = str(obj.get("mime_type") or mimetypes.guess_type(name)[0] or default_mime)
            return {"kind": key, "file_id": obj["file_id"], "name": name, "mime": mime,
                    "size": int(obj.get("file_size") or 0)}
    return None


def _tokens(text: str) -> List[str]:
    words = re.findall(r"[a-z0-9؀-ۿ]+", text.lower())
    return [w for w in words if len(w) >= 3 and w not in _STOP]


def pick_target(text: str, candidates: List[Dict[str, str]], current_id: Optional[str]) -> Optional[Dict[str, str]]:
    """The idea Amr named in his message: the title sharing the most words with it (a clear winner
    only), or the current conversation when he says "this idea"/"current". None if unclear."""
    words = _tokens(text)
    scored = []
    for cand in candidates:
        title_words = _tokens(cand["title"])
        score = sum(1 for w in words if any(t.startswith(w[:5]) or w.startswith(t[:5]) for t in title_words))
        scored.append((score, cand))
    scored.sort(key=lambda item: item[0], reverse=True)
    if scored and scored[0][0] >= 1 and (len(scored) == 1 or scored[0][0] > scored[1][0]):
        return scored[0][1]
    if current_id and _CURRENT_RE.search(text or ""):
        match = next((c for c in candidates if c["id"] == current_id), None)
        return match or {"id": current_id, "title": "the current conversation"}
    return None
