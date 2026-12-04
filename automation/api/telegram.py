"""Vercel Python Serverless Function: Telegram -> Gemini -> Notion -> GitHub."""

import base64
import datetime
import hmac
import json
import os
import re
from http.server import BaseHTTPRequestHandler
from typing import Any, Dict, List, Optional, Tuple

import requests

from lib.prompts import (
    AMR_VOICE_AND_DISCOVERY_SYSTEM_PROMPT,
    build_draft_prompt,
    build_revision_prompt,
)

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_ALLOWED_CHAT_ID = os.environ.get("TELEGRAM_ALLOWED_CHAT_ID", "")
TELEGRAM_WEBHOOK_SECRET = os.environ.get("TELEGRAM_WEBHOOK_SECRET", "")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
NOTION_TOKEN = os.environ.get("NOTION_TOKEN", "")
NOTION_DATABASE_ID = os.environ.get("NOTION_DATABASE_ID", "")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
GITHUB_REPO = os.environ.get("GITHUB_REPO", "amrZ9/amr_website")
SITE_URL = os.environ.get("SITE_URL", "https://amrz9.com")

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
# Gemini helper (handles text + voice audio natively in 1 call)
# ---------------------------------------------------------------------------

def call_gemini(prompt: str, audio_bytes: Optional[bytes] = None, audio_mime: str = "audio/ogg") -> Dict[str, Any]:
    parts: List[Dict[str, Any]] = []
    if audio_bytes:
        parts.append({
            "inline_data": {
                "mime_type": audio_mime,
                "data": base64.b64encode(audio_bytes).decode("utf-8"),
            }
        })
    parts.append({"text": prompt})

    models_to_try = [GEMINI_MODEL, "gemini-2.5-flash", "gemini-2.0-flash"]
    seen = set()
    resp = None
    for model in models_to_try:
        if model in seen:
            continue
        seen.add(model)
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={GEMINI_API_KEY}"
        )
        body = {
            "system_instruction": {"parts": [{"text": AMR_VOICE_AND_DISCOVERY_SYSTEM_PROMPT}]},
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"response_mime_type": "application/json"},
        }
        resp = requests.post(url, json=body, timeout=50)
        if resp.status_code != 404:
            break
    assert resp is not None
    resp.raise_for_status()
    raw_text = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    raw_text = re.sub(r"^```json\s*|\s*```$", "", raw_text, flags=re.DOTALL)
    return json.loads(raw_text)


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


# ---------------------------------------------------------------------------
# Vercel HTTP Handler
# ---------------------------------------------------------------------------

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"ok": True, "service": "amrz9-blog-automation"}).encode())

    def do_POST(self):
        provided = self.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if not TELEGRAM_WEBHOOK_SECRET or not hmac.compare_digest(provided, TELEGRAM_WEBHOOK_SECRET):
            self.send_response(403)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"ok":false,"error":"forbidden"}')
            return

        length = int(self.headers.get("Content-Length", "0"))
        update = json.loads(self.rfile.read(length).decode("utf-8") or "{}")

        try:
            if "callback_query" in update:
                cb = update["callback_query"]
                chat_id = cb["message"]["chat"]["id"]
                if not TELEGRAM_ALLOWED_CHAT_ID or str(chat_id) != str(TELEGRAM_ALLOWED_CHAT_ID):
                    return self._ok()

                data = cb.get("data", "")
                tg_answer_callback(cb["id"])

                if data.startswith("publish:"):
                    page_id = data.split(":", 1)[1]
                    page, body_md = notion_read_page(page_id)
                    props = page["properties"]
                    title = "".join(t["plain_text"] for t in props["Title"]["title"])
                    raw_slug = "".join(t["plain_text"] for t in props["Slug"]["rich_text"]) or "post"
                    slug = re.sub(r"[^a-z0-9-]", "", raw_slug.lower().strip()) or "post"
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
                if not TELEGRAM_ALLOWED_CHAT_ID or str(chat_id) != str(TELEGRAM_ALLOWED_CHAT_ID):
                    return self._ok()

                voice = msg.get("voice")
                text = (msg.get("text") or "").strip()

                if text == "/start":
                    tg_send(
                        chat_id,
                        f"👋 Ready, Amr!\nYour chat ID is <code>{chat_id}</code>.\n\n"
                        "Send me a <b>voice note</b> or <b>text idea</b> and I'll draft an "
                        "SEO/AEO/GEO-ready article straight into Notion.",
                    )
                    return self._ok()

                if voice:
                    tg_send(chat_id, "🎙 Listening & drafting into Notion...")
                    audio, mime = tg_download_voice(voice["file_id"])
                    draft = call_gemini(build_draft_prompt("Transcribe this voice note and turn Amr's idea into an article."), audio, mime)
                elif text:
                    tg_send(chat_id, "✍️ Drafting into Notion...")
                    draft = call_gemini(build_draft_prompt(text))
                else:
                    return self._ok()

                page_id, page_url = notion_create_draft(draft)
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
