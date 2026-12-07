"""Vercel Python Serverless Function: Conversational Mr. Blog (Telegram -> Gemini -> Notion -> GitHub)."""

import base64
import datetime
import json
import os
import re
from http.server import BaseHTTPRequestHandler
from typing import Any, Dict, List, Optional, Tuple

import requests

from lib.prompts import (
    AMR_INTERVIEWER_SYSTEM_PROMPT,
    AMR_VOICE_AND_DISCOVERY_SYSTEM_PROMPT,
    build_draft_prompt,
    build_interview_prompt,
)

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_ALLOWED_CHAT_ID = os.environ.get("TELEGRAM_ALLOWED_CHAT_ID", "")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
NOTION_TOKEN = os.environ.get("NOTION_TOKEN", "")
NOTION_DATABASE_ID = os.environ.get("NOTION_DATABASE_ID", "")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
GITHUB_REPO = os.environ.get("GITHUB_REPO", "amrZ9/amr_website")
SITE_URL = os.environ.get("SITE_URL", "https://www.amrz9.com")

SESSION_SLUG = "_active_interview_session"

NOTION_HEADERS = {
    "Authorization": f"Bearer {NOTION_TOKEN}",
    "Content-Type": "application/json",
    "Notion-Version": "2022-06-28",
}


# ---------------------------------------------------------------------------
# Telegram helpers
# ---------------------------------------------------------------------------

def tg_send(chat_id: int, text: str, reply_markup: Optional[Dict[str, Any]] = None) -> None:
    payload: Dict[str, Any] = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    requests.post(
        f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
        json=payload,
        timeout=15,
    )


def tg_answer_callback(callback_id: str, text: str = "Working on it...") -> None:
    requests.post(
        f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/answerCallbackQuery",
        json={"callback_query_id": callback_id, "text": text},
        timeout=10,
    )


def tg_download_voice(file_id: str) -> Tuple[bytes, str]:
    meta = requests.get(
        f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getFile",
        params={"file_id": file_id},
        timeout=15,
    ).json()
    file_path = meta["result"]["file_path"]
    audio = requests.get(
        f"https://api.telegram.org/file/bot{TELEGRAM_BOT_TOKEN}/{file_path}",
        timeout=30,
    ).content
    mime = "audio/ogg" if file_path.endswith(".oga") or file_path.endswith(".ogg") else "audio/mpeg"
    return audio, mime


# ---------------------------------------------------------------------------
# Gemini helper (text + voice audio natively, with automatic model fallback)
# ---------------------------------------------------------------------------

def _pick_gemini_model(headers: Dict[str, str]) -> str:
    """Auto-discover the best available Gemini Flash model for this API key."""
    r = requests.get("https://generativelanguage.googleapis.com/v1beta/models", headers=headers, timeout=15)
    r.raise_for_status()
    models = r.json().get("models", [])
    candidates = [
        m["name"].replace("models/", "")
        for m in models
        if "generateContent" in m.get("supportedGenerationMethods", [])
        and "gemini" in m.get("name", "").lower()
    ]
    # Prefer standard text/multimodal flash models (exclude tts, image, audio, embedding, live)
    excluded = ("tts", "image", "audio", "embedding", "live", "vision", "lite")
    flash = [
        c for c in candidates
        if "flash" in c.lower() and not any(bad in c.lower() for bad in excluded)
    ]
    if flash:
        return flash[-1]
    if candidates:
        return candidates[-1]
    return GEMINI_MODEL


def _call_gemini_raw(
    system_prompt: str,
    user_prompt: str,
    audio_bytes: Optional[bytes] = None,
    audio_mime: str = "audio/ogg",
    json_mode: bool = False,
) -> str:
    parts: List[Dict[str, Any]] = []
    if audio_bytes:
        parts.append({
            "inline_data": {
                "mime_type": audio_mime,
                "data": base64.b64encode(audio_bytes).decode("utf-8"),
            }
        })
    parts.append({"text": user_prompt})

    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": GEMINI_API_KEY,
    }
    model = _pick_gemini_model(headers)
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body: Dict[str, Any] = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": parts}],
    }
    if json_mode:
        body["generationConfig"] = {"response_mime_type": "application/json"}
    resp = requests.post(url, headers=headers, json=body, timeout=50)
    if not resp.ok:
        raise RuntimeError(f"Gemini ({model}) {resp.status_code}: {resp.text[:250]}")
    return resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()


def call_gemini_interview(
    transcript: str,
    latest_input: str,
    audio_bytes: Optional[bytes] = None,
    audio_mime: str = "audio/ogg",
) -> Tuple[str, str]:
    """Returns (transcribed_or_cleaned_user_text, interviewer_reply)."""
    if audio_bytes:
        # Ask Gemini to transcribe + respond in one JSON call so we save the transcript cleanly
        prompt = (
            f"{build_interview_prompt(transcript, '(Voice note attached)')}\n\n"
            'Return ONLY valid JSON: {"userSaid": "clean summary/transcript of Amr\'s voice note", '
            '"reply": "your short conversational reaction + 2-3 sharp follow-up questions"}'
        )
        raw = _call_gemini_raw(AMR_INTERVIEWER_SYSTEM_PROMPT, prompt, audio_bytes, audio_mime, json_mode=True)
        raw = re.sub(r"^```json\s*|\s*```$", "", raw, flags=re.DOTALL)
        parsed = json.loads(raw)
        return parsed.get("userSaid", "[voice note]"), parsed.get("reply", "")

    reply = _call_gemini_raw(
        AMR_INTERVIEWER_SYSTEM_PROMPT,
        build_interview_prompt(transcript, latest_input),
        json_mode=False,
    )
    return latest_input, reply


def call_gemini_draft(transcript: str) -> Dict[str, Any]:
    raw = _call_gemini_raw(
        AMR_VOICE_AND_DISCOVERY_SYSTEM_PROMPT,
        build_draft_prompt(transcript),
        json_mode=True,
    )
    raw = re.sub(r"^```json\s*|\s*```$", "", raw, flags=re.DOTALL)
    return json.loads(raw)


# ---------------------------------------------------------------------------
# Notion Session Store (keeps interview memory across serverless calls)
# ---------------------------------------------------------------------------

def notion_get_session() -> Tuple[Optional[str], str]:
    resp = requests.post(
        f"https://api.notion.com/v1/databases/{NOTION_DATABASE_ID}/query",
        headers=NOTION_HEADERS,
        json={"filter": {"property": "Slug", "rich_text": {"equals": SESSION_SLUG}}},
        timeout=15,
    )
    resp.raise_for_status()
    results = resp.json().get("results", [])
    if not results:
        return None, ""
    page_id = results[0]["id"]
    _, transcript = notion_read_page(page_id)
    return page_id, transcript


def notion_append_session(page_id: Optional[str], amr_msg: str, bot_reply: str) -> str:
    new_blocks = [
        {
            "object": "block",
            "type": "paragraph",
            "paragraph": {"rich_text": [{"type": "text", "text": {"content": f"Amr: {amr_msg[:1800]}"}}]},
        },
        {
            "object": "block",
            "type": "paragraph",
            "paragraph": {"rich_text": [{"type": "text", "text": {"content": f"Mr. Blog: {bot_reply[:1800]}"}}]},
        },
    ]
    if not page_id:
        payload = {
            "parent": {"database_id": NOTION_DATABASE_ID},
            "properties": {
                "Title": {"title": [{"text": {"content": "🎙 Active Interview Session (Mr. Blog)"}}]},
                "Slug": {"rich_text": [{"text": {"content": SESSION_SLUG}}]},
                "Status": {"select": {"name": "Draft"}},
                "Cluster": {"rich_text": [{"text": {"content": "Session"}}]},
            },
            "children": new_blocks,
        }
        resp = requests.post("https://api.notion.com/v1/pages", headers=NOTION_HEADERS, json=payload, timeout=20)
        resp.raise_for_status()
        return resp.json()["id"]

    requests.patch(
        f"https://api.notion.com/v1/blocks/{page_id}/children",
        headers=NOTION_HEADERS,
        json={"children": new_blocks},
        timeout=15,
    )
    return page_id


def notion_clear_session(page_id: Optional[str]) -> None:
    if not page_id:
        return
    requests.patch(
        f"https://api.notion.com/v1/pages/{page_id}",
        headers=NOTION_HEADERS,
        json={"archived": True},
        timeout=15,
    )


# ---------------------------------------------------------------------------
# Notion helpers (drafting, editing & tracking)
# ---------------------------------------------------------------------------

def markdown_to_notion_blocks(md: str) -> List[Dict[str, Any]]:
    blocks: List[Dict[str, Any]] = []
    for line in md.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("### "):
            blocks.append({
                "object": "block",
                "type": "heading_3",
                "heading_3": {"rich_text": [{"type": "text", "text": {"content": stripped[4:]}}]},
            })
        elif stripped.startswith("## "):
            blocks.append({
                "object": "block",
                "type": "heading_2",
                "heading_2": {"rich_text": [{"type": "text", "text": {"content": stripped[3:]}}]},
            })
        elif stripped.startswith("> "):
            blocks.append({
                "object": "block",
                "type": "quote",
                "quote": {"rich_text": [{"type": "text", "text": {"content": stripped[2:]}}]},
            })
        elif stripped.startswith("- ") or stripped.startswith("* "):
            blocks.append({
                "object": "block",
                "type": "bulleted_list_item",
                "bulleted_list_item": {"rich_text": [{"type": "text", "text": {"content": stripped[2:]}}]},
            })
        else:
            blocks.append({
                "object": "block",
                "type": "paragraph",
                "paragraph": {"rich_text": [{"type": "text", "text": {"content": stripped[:1900]}}]},
            })
    return blocks[:95]


def notion_create_draft(draft: Dict[str, Any]) -> Tuple[str, str]:
    payload = {
        "parent": {"database_id": NOTION_DATABASE_ID},
        "properties": {
            "Title": {"title": [{"text": {"content": draft["title"][:200]}}]},
            "Slug": {"rich_text": [{"text": {"content": draft["slug"][:100]}}]},
            "Status": {"select": {"name": "Draft"}},
            "Primary Keyword": {"rich_text": [{"text": {"content": draft.get("primaryKeyword", "")[:150]}}]},
            "Cluster": {"rich_text": [{"text": {"content": draft.get("cluster", "Growth")[:100]}}]},
            "Meta JSON": {"rich_text": [{"text": {"content": json.dumps({
                "description": draft.get("description", ""),
                "primaryKeyword": draft.get("primaryKeyword", ""),
                "secondaryKeywords": draft.get("secondaryKeywords", []),
                "searchIntent": draft.get("searchIntent", "opinion"),
                "cluster": draft.get("cluster", "Growth"),
                "contentType": draft.get("contentType", "opinion"),
                "tags": draft.get("tags", []),
                "socialPost": draft.get("socialPost", ""),
            })[:1900]}}]},
        },
        "children": markdown_to_notion_blocks(draft["bodyMarkdown"]),
    }
    resp = requests.post("https://api.notion.com/v1/pages", headers=NOTION_HEADERS, json=payload, timeout=20)
    resp.raise_for_status()
    data = resp.json()
    return data["id"], data["url"]


def notion_read_page(page_id: str) -> Tuple[Dict[str, Any], str]:
    page = requests.get(f"https://api.notion.com/v1/pages/{page_id}", headers=NOTION_HEADERS, timeout=15).json()
    blocks = requests.get(
        f"https://api.notion.com/v1/blocks/{page_id}/children?page_size=100",
        headers=NOTION_HEADERS,
        timeout=15,
    ).json().get("results", [])

    lines: List[str] = []
    for b in blocks:
        btype = b.get("type")
        rich = b.get(btype, {}).get("rich_text", [])
        text = "".join(r.get("plain_text", "") for r in rich).strip()
        if not text:
            continue
        if btype == "heading_2":
            lines.append(f"## {text}")
        elif btype == "heading_3":
            lines.append(f"### {text}")
        elif btype == "quote":
            lines.append(f"> {text}")
        elif btype == "bulleted_list_item":
            lines.append(f"- {text}")
        elif btype == "numbered_list_item":
            lines.append(f"1. {text}")
        else:
            lines.append(text)
    return page, "\n\n".join(lines)


def notion_mark_status(page_id: str, status: str) -> None:
    requests.patch(
        f"https://api.notion.com/v1/pages/{page_id}",
        headers=NOTION_HEADERS,
        json={"properties": {"Status": {"select": {"name": status}}}},
        timeout=15,
    )


# ---------------------------------------------------------------------------
# GitHub publisher (single source of truth: content/blog/<slug>.md)
# ---------------------------------------------------------------------------

def publish_to_github(slug: str, markdown_file: str, title: str) -> str:
    path = f"content/blog/{slug}.md"
    url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/{path}"
    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
    }
    existing = requests.get(url, headers=headers, timeout=15)
    payload: Dict[str, Any] = {
        "message": f"Publish blog post: {title}",
        "content": base64.b64encode(markdown_file.encode("utf-8")).decode("utf-8"),
        "branch": "main",
    }
    if existing.status_code == 200:
        payload["sha"] = existing.json()["sha"]
    resp = requests.put(url, headers=headers, json=payload, timeout=20)
    resp.raise_for_status()
    return f"{SITE_URL}/blog/{slug}"


def build_frontmatter_file(title: str, meta: Dict[str, Any], body_md: str) -> str:
    today = datetime.date.today().isoformat()
    tags = json.dumps(meta.get("tags", []))
    secondary = json.dumps(meta.get("secondaryKeywords", []))
    desc = str(meta.get("description", "")).replace('"', '\\"')
    safe_title = title.replace('"', '\\"')
    return (
        f"---\n"
        f'title: "{safe_title}"\n'
        f'description: "{desc}"\n'
        f'date: "{today}"\n'
        f'updatedAt: "{today}"\n'
        f'author: "Amr Ahmed A.Aziz"\n'
        f'primaryKeyword: "{meta.get("primaryKeyword", "")}"\n'
        f"secondaryKeywords: {secondary}\n"
        f'searchIntent: "{meta.get("searchIntent", "opinion")}"\n'
        f'cluster: "{meta.get("cluster", "Growth")}"\n'
        f'contentType: "{meta.get("contentType", "opinion")}"\n'
        f'schemaType: "BlogPosting"\n'
        f"tags: {tags}\n"
        f"published: true\n"
        f"---\n\n"
        f"{body_md.strip()}\n"
    )


def handle_draft_from_session(chat_id: int) -> None:
    session_id, transcript = notion_get_session()
    if not transcript.strip():
        tg_send(chat_id, "Send me a topic or voice note first so we can talk through your angle!")
        return

    tg_send(chat_id, "✍️ Synthesizing our conversation into a polished Notion draft...")
    draft = call_gemini_draft(transcript)
    page_id, page_url = notion_create_draft(draft)
    notion_clear_session(session_id)

    tg_send(
        chat_id,
        f"📝 <b>Draft ready:</b> {draft['title']}\n"
        f"🎯 <b>Keyword:</b> {draft.get('primaryKeyword', '-')}\n"
        f"🔗 <a href=\"{page_url}\">Open & Edit in Notion</a>",
        reply_markup={
            "inline_keyboard": [
                [
                    {"text": "✅ Publish to amrz9.com", "callback_data": f"publish:{page_id}"},
                    {"text": "❌ Archive", "callback_data": f"archive:{page_id}"},
                ]
            ]
        },
    )


# ---------------------------------------------------------------------------
# Vercel HTTP Handler
# ---------------------------------------------------------------------------

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"ok": True, "service": "amrz9-blog-automation", "mode": "interviewer"}).encode())

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        update = json.loads(self.rfile.read(length).decode("utf-8") or "{}")

        try:
            if "callback_query" in update:
                cb = update["callback_query"]
                chat_id = cb["message"]["chat"]["id"]
                if TELEGRAM_ALLOWED_CHAT_ID and str(chat_id) != str(TELEGRAM_ALLOWED_CHAT_ID):
                    return self._ok()

                data = cb.get("data", "")
                tg_answer_callback(cb["id"])

                if data == "draft_now":
                    handle_draft_from_session(chat_id)

                elif data == "new_topic":
                    session_id, _ = notion_get_session()
                    notion_clear_session(session_id)
                    tg_send(chat_id, "🆕 Fresh slate! Send me your next topic or voice note.")

                elif data.startswith("publish:"):
                    page_id = data.split(":", 1)[1]
                    page, body_md = notion_read_page(page_id)
                    props = page["properties"]
                    title = "".join(t["plain_text"] for t in props["Title"]["title"])
                    slug = "".join(t["plain_text"] for t in props["Slug"]["rich_text"]) or "post"
                    meta_str = "".join(t["plain_text"] for t in props["Meta JSON"]["rich_text"])
                    meta = json.loads(meta_str) if meta_str else {}

                    full_md = build_frontmatter_file(title, meta, body_md)
                    live_url = publish_to_github(slug, full_md, title)
                    notion_mark_status(page_id, "Published")

                    social = meta.get("socialPost", "").replace("[LINK]", live_url)
                    tg_send(
                        chat_id,
                        f"✅ <b>Published!</b>\n\n<b>{title}</b>\n{live_url}\n\n"
                        f"<b>Ready-to-post LinkedIn/X caption:</b>\n{social}",
                    )

                elif data.startswith("archive:"):
                    page_id = data.split(":", 1)[1]
                    notion_mark_status(page_id, "Archived")
                    tg_send(chat_id, "🗄 Draft archived in Notion.")

            elif "message" in update:
                msg = update["message"]
                chat_id = msg["chat"]["id"]
                if TELEGRAM_ALLOWED_CHAT_ID and str(chat_id) != str(TELEGRAM_ALLOWED_CHAT_ID):
                    return self._ok()

                voice = msg.get("voice")
                text = (msg.get("text") or "").strip()

                if text == "/start":
                    tg_send(
                        chat_id,
                        f"👋 Ready, Amr! (Chat ID: <code>{chat_id}</code>)\n\n"
                        "Tell me a topic or send a <b>voice note</b>. I'll ask you smart follow-up "
                        "questions to pull out your real take — then tap <b>✍️ Draft Article</b> when you're ready!",
                    )
                    return self._ok()

                if text in ("/new", "new topic"):
                    session_id, _ = notion_get_session()
                    notion_clear_session(session_id)
                    tg_send(chat_id, "🆕 Fresh slate! What do you want to talk about next?")
                    return self._ok()

                if text in ("/draft", "draft it"):
                    handle_draft_from_session(chat_id)
                    return self._ok()

                if not voice and not text:
                    return self._ok()

                session_id, transcript = notion_get_session()
                if voice:
                    audio, mime = tg_download_voice(voice["file_id"])
                    user_said, reply = call_gemini_interview(transcript, "", audio, mime)
                else:
                    user_said, reply = call_gemini_interview(transcript, text)

                notion_append_session(session_id, user_said, reply)
                tg_send(
                    chat_id,
                    reply,
                    reply_markup={
                        "inline_keyboard": [
                            [
                                {"text": "✍️ Draft Article to Notion", "callback_data": "draft_now"},
                                {"text": "🆕 New Topic", "callback_data": "new_topic"},
                            ]
                        ]
                    },
                )
        except Exception as exc:
            chat_id = (
                update.get("message", {}).get("chat", {}).get("id")
                or update.get("callback_query", {}).get("message", {}).get("chat", {}).get("id")
            )
            if chat_id:
                safe_err = re.sub(r"key=[^&\s]+", "key=***", str(exc))
                tg_send(chat_id, f"⚠️ Error: <code>{safe_err[:300]}</code>")

        return self._ok()

    def _ok(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"ok":true}')
