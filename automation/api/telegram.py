"""Vercel Python function: Mr. Blog, an interviewing ghostwriter on Telegram.

Telegram (text / voice) → interview (Gemini, Claude as backup) → keyword research + web research
→ draft + edit (Claude when configured, else Gemini) → Notion draft → revise / pick title
→ publish to GitHub (content/blog/<slug>.md) → site rebuilds → IndexNow ping.
"""

import hmac
import json
import os
import sys
import traceback
from http.server import BaseHTTPRequestHandler
from typing import Any, Dict, Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import claude, config, content, gemini, notion, seo_tools, setup, writer  # noqa: E402
from lib.tg import Deadline, answer_callback, download_file, esc, send, typing  # noqa: E402

MAIN_BUTTONS = [[("✍️ Draft Article", "draft_now"), ("🆕 New Topic", "new_topic")]]

HELP_TEXT = (
    "<b>Mr. Blog</b>: I interview you, then write the post in your voice.\n\n"
    "1. Send a topic as text or a <b>voice note</b> (or pick a saved idea with /ideas). "
    "I'll ask sharp follow-ups.\n"
    "2. Tap <b>✍️ Draft Article</b> when you've said enough. I research, write, and edit it, "
    "then save it to Notion with an SEO check.\n"
    "3. Edit in Notion if you like, tap <b>✏️ Revise</b> to ask for changes, or pick another title.\n"
    "4. Tap <b>🚀 Publish</b>, confirm, and it goes live on amrz9.com.\n\n"
    "<b>Commands</b>\n"
    "/new: start a fresh topic\n"
    "/idea &lt;thought&gt;: save an idea to Notion for later\n"
    "/ideas: pick a saved idea and start the interview\n"
    "/draft: write the article from our conversation\n"
    "/revise &lt;what to change&gt;: revise the latest draft\n"
    "/drafts: list unpublished drafts\n"
    "/cancel: stop waiting for revision instructions\n"
    "/status: check the bot's setup"
)


# ---------------------------------------------------------------------------
# Messages
# ---------------------------------------------------------------------------

def draft_buttons(page_id: str, title_options: Optional[list] = None):
    rows = [[("🚀 Publish", f"publish:{page_id}"), ("✏️ Revise", f"revise:{page_id}")]]
    for idx, option in enumerate((title_options or [])[:2]):
        label = option if len(option) <= 40 else option[:38] + "…"
        rows.append([(f"🔤 {label}", f"t:{idx}:{page_id}")])
    rows.append([("🗄 Archive", f"archive:{page_id}")])
    return rows


def seo_lines(title: str, meta: Dict[str, Any], body: str) -> str:
    report = content.seo_report(title, meta, body)
    passed = sum(1 for item in report if item["ok"])
    failed = [item["label"] for item in report if not item["ok"]]
    text = f"📊 <b>SEO check:</b> {passed}/{len(report)} passed"
    if failed:
        text += "\n" + "\n".join(f"  ⚠️ {esc(label)}" for label in failed[:6])
    return text


def send_draft_summary(chat_id: int, draft: Dict[str, Any], page: Dict[str, Any]) -> None:
    lines = [
        f"📝 <b>Draft ready:</b> {esc(draft['title'])}",
        f"🎯 <b>Keyword:</b> {esc(draft.get('primaryKeyword') or '-')}",
        f"📏 {content.word_count(draft['bodyMarkdown'])} words · /blog/{esc(draft['slug'])}",
        "",
        seo_lines(draft["title"], draft, draft["bodyMarkdown"]),
    ]
    if draft.get("editorNotes"):
        lines += ["", "🧐 <b>Editor notes:</b>"] + [f"  • {esc(n)}" for n in draft["editorNotes"][:5]]
    if draft.get("searchQueries"):
        lines += ["", "🔑 <b>People search for:</b> " + esc(", ".join(draft["searchQueries"][:5]))]
    if draft.get("research"):
        lines += ["", f"🔎 Research used ({len(draft.get('sources') or [])} sources). Check the facts before publishing."]
    if draft.get("titleOptions"):
        lines += ["", "Prefer another title? Tap one below."]
    lines += ["", f'🔗 <a href="{esc(page["url"])}">Open &amp; edit in Notion</a>']
    send(chat_id, "\n".join(lines), draft_buttons(page["id"], draft.get("titleOptions")))


# ---------------------------------------------------------------------------
# Actions
# ---------------------------------------------------------------------------

def do_interview(chat_id: int, text: str, voice: Optional[Dict[str, Any]], deadline: Deadline) -> None:
    typing(chat_id)
    session_id, transcript = notion.get_session()
    audio = download_file(voice["file_id"]) if voice else None
    said, reply = writer.interview_turn(transcript, text, deadline, audio)
    notion.append_session(session_id, [("Amr", said), ("Mr. Blog", reply)])
    prefix = f"🎙 <i>I heard:</i> {esc(said[:600])}\n\n" if voice else ""
    send(chat_id, prefix + esc(reply), MAIN_BUTTONS)


def do_draft(chat_id: int, state: notion.BotState, deadline: Deadline) -> None:
    session_id, transcript = notion.get_session()
    if not transcript.strip():
        send(chat_id, "Send me a topic or a voice note first so we can work out your angle.")
        return
    if writer.count_exchanges(transcript) < 2:
        send(chat_id, "ℹ️ We've only had one exchange, so the draft may be thin. Writing it anyway...")

    draft = writer.run_draft_pipeline(transcript, deadline, lambda msg: send(chat_id, esc(msg)))
    page = writer.save_draft_to_notion(draft, idea_id=state.get("ideaId"))
    notion.clear_session(session_id)
    state.data.pop("ideaId", None)
    state.set("currentDraft", page["id"])
    send_draft_summary(chat_id, draft, page)


def do_revise(chat_id: int, page_id: str, request: str, state: notion.BotState, deadline: Deadline) -> None:
    send(chat_id, "✏️ Revising the draft (your Notion edits are kept)...")
    result = writer.revise_draft(page_id, request, deadline)
    page = result["page"]
    state.data.pop("awaitingRevision", None)
    state.set("currentDraft", page["id"])
    lines = [
        f"✅ <b>Revised:</b> {esc(result['title'])}",
        esc(result["summary"]),
        "",
        seo_lines(result["title"], result["meta"], result["body"]),
        "",
        f'🔗 <a href="{esc(page["url"])}">Open in Notion</a> (the previous version is in Notion\'s trash)',
    ]
    send(chat_id, "\n".join(lines), draft_buttons(page["id"], result["meta"].get("titleOptions")))


def do_publish(chat_id: int, page_id: str, deadline: Deadline) -> None:
    send(chat_id, "🚀 Publishing...")
    result = writer.publish(page_id)
    if not result["ok"]:
        problems = "\n".join(f"  • {esc(p)}" for p in result["problems"])
        send(chat_id, f"⛔ <b>Not published.</b> Fix these in Notion, then tap Publish again:\n{problems}",
             [[("🚀 Publish", f"publish:{page_id}")]])
        return
    action = "Updated" if result["updated"] else "Published"
    extra = f"\n🖼 {result['images']} image(s) copied from Notion." if result["images"] else ""
    send(
        chat_id,
        f"✅ <b>{action}!</b> {esc(result['title'])}\n{esc(result['url'])}\n"
        f"<i>The site rebuilds in about a minute.</i>{extra}\n\n"
        f"<b>Ready-to-post LinkedIn/X caption:</b>\n{esc(result['social'])}",
    )
    # Tell Bing and friends right away (Google picks it up from the sitemap).
    ping = seo_tools.indexnow(result["indexUrls"], deadline, wait_for=result["url"],
                              wait_budget=max(0.0, min(150.0, deadline.remaining() - 30)))
    if ping["ok"]:
        send(chat_id, "📡 Search engines notified (IndexNow: Bing, Yandex and others).")
    else:
        send(chat_id, f"📡 IndexNow ping skipped: {esc(ping['reason'])}. Search engines will still find it via the sitemap.")


def do_save_idea(chat_id: int, raw: str, deadline: Deadline) -> None:
    typing(chat_id)
    idea = writer.create_idea(raw, deadline)
    lines = [f"💡 <b>Saved idea:</b> {esc(idea['title'])}"]
    if idea["angle"]:
        lines.append(esc(idea["angle"]))
    lines += ["", f'<a href="{esc(idea["page"]["url"])}">Open in Notion</a> · /ideas to write one']
    send(chat_id, "\n".join(lines), [[("🎙 Interview me on this now", f"idea:{idea['page']['id']}")]])


def do_list_ideas(chat_id: int) -> None:
    ideas = [notion.page_props(p) for p in notion.list_ideas()]
    if not ideas:
        send(chat_id, "No saved ideas. Save one with /idea followed by your thought.")
        return
    rows = []
    for idea in ideas:
        label = idea["title"] if len(idea["title"]) <= 48 else idea["title"][:46] + "…"
        rows.append([(f"💡 {label}", f"idea:{idea['id']}")])
    send(chat_id, "💡 <b>Your ideas</b> (highest priority first). Tap one to start the interview:", rows)


def do_start_idea(chat_id: int, idea_id: str, state: notion.BotState, deadline: Deadline) -> None:
    typing(chat_id)
    brief = writer.idea_brief(idea_id)
    session_id, _ = notion.get_session()
    notion.clear_session(session_id)
    seed = f"Topic from Amr's idea list: {brief['title']}"
    if brief["keyword"]:
        seed += f" (keyword: {brief['keyword']})"
    seed += f"\n{brief['notes']}"
    said, reply = writer.interview_turn(f"**Mr. Blog:** {seed}", f"Let's write about: {brief['title']}", deadline)
    notion.append_session(None, [("Mr. Blog", seed), ("Amr", said), ("Mr. Blog", reply)])
    state.set("ideaId", brief["id"])
    send(chat_id, f"🎙 <b>{esc(brief['title'])}</b>\n\n{esc(reply)}", MAIN_BUTTONS)


def do_list_drafts(chat_id: int) -> None:
    drafts = [notion.page_props(p) for p in notion.recent_drafts()]
    if not drafts:
        send(chat_id, "No unpublished drafts. Send me a topic to start one.")
        return
    for d in drafts:
        send(chat_id, f'📝 <b>{esc(d["title"])}</b>\n<a href="{esc(d["url"])}">Open in Notion</a>',
             draft_buttons(d["id"]))


def do_choose_title(chat_id: int, idx: int, page_id: str) -> None:
    props = notion.page_props(notion.get_page(page_id))
    options = list(props["meta"].get("titleOptions") or [])
    if idx >= len(options):
        send(chat_id, "That title option is no longer available.")
        return
    new_title = options[idx]
    options[idx] = props["title"]  # keep the old title as an option
    props["meta"]["titleOptions"] = options
    notion.update_props(page_id, title=new_title, meta=props["meta"])
    send(chat_id, f"🔤 Title changed to <b>{esc(new_title)}</b>", draft_buttons(page_id, options))


def gemini_pick(tier: str) -> str:
    pinned = config.GEMINI_PRO_MODEL if tier == "pro" else config.GEMINI_MODEL
    return pinned or (gemini.discover_models()[tier] or [""])[0]


def do_status(chat_id: int) -> None:
    missing = config.missing_settings()
    hook = setup.webhook_info()
    hook_line = f"Webhook: {esc(hook.get('url') or 'not set')} · pending {hook.get('pending_update_count', 0)}"
    if hook.get("last_error_message"):
        hook_line += f"\nLast delivery error: {esc(hook['last_error_message'])}"
    lines = [
        "<b>Mr. Blog status</b>",
        hook_line,
        f"Writer: {esc(claude.describe() or 'Gemini ' + (gemini_pick('pro') or '?'))}",
        f"Chat &amp; research: Gemini {esc(gemini_pick('flash') or '?')}"
        + (" (Claude as backup)" if claude.enabled() else ""),
        f"Research: {'on' if config.RESEARCH_ENABLED else 'off'} · Branch: {esc(config.GITHUB_BRANCH)}",
        f"Site: {esc(config.SITE_URL)}",
        ("⚠️ Missing: " + esc(", ".join(missing))) if missing else "✅ All settings present",
    ]
    send(chat_id, "\n".join(lines))


# ---------------------------------------------------------------------------
# Update routing
# ---------------------------------------------------------------------------

def handle_callback(cb: Dict[str, Any], state: notion.BotState, deadline: Deadline) -> None:
    chat_id = cb["message"]["chat"]["id"]
    data = cb.get("data", "")
    answer_callback(cb["id"])

    if data == "draft_now":
        do_draft(chat_id, state, deadline)
    elif data == "new_topic":
        session_id, _ = notion.get_session()
        notion.clear_session(session_id)
        state.data.pop("ideaId", None)
        state.save()
        send(chat_id, "🆕 Fresh slate! Send me your next topic or voice note.")
    elif data.startswith("publish:"):
        page_id = data.split(":", 1)[1]
        props = notion.page_props(notion.get_page(page_id))
        slug = content.slugify(props["slug"], fallback=content.slugify(props["title"]))
        send(
            chat_id,
            f"Publish <b>{esc(props['title'])}</b> to {esc(config.SITE_URL)}/blog/{esc(slug)}?\n"
            "It goes live for everyone in about a minute.",
            [[("✅ Yes, publish", f"go:{page_id}"), ("Not yet", "noop")]],
        )
    elif data.startswith("go:"):
        do_publish(chat_id, data.split(":", 1)[1], deadline)
    elif data.startswith("idea:"):
        do_start_idea(chat_id, data.split(":", 1)[1], state, deadline)
    elif data.startswith("revise:"):
        state.set("awaitingRevision", data.split(":", 1)[1])
        send(chat_id, "✏️ What should I change? Send text or a voice note (e.g. \"punchier intro, "
                      "add the Paymob story, cut the FAQ\"). /cancel to stop.")
    elif data.startswith("t:"):
        _, idx, page_id = data.split(":", 2)
        do_choose_title(chat_id, int(idx), page_id)
    elif data.startswith("archive:"):
        notion.update_props(data.split(":", 1)[1], status="Archived")
        send(chat_id, "🗄 Draft archived in Notion.")


def handle_message(msg: Dict[str, Any], state: notion.BotState, deadline: Deadline) -> None:
    chat_id = msg["chat"]["id"]
    voice = msg.get("voice") or msg.get("audio")
    text = (msg.get("text") or msg.get("caption") or "").strip()
    command, _, arg = text.partition(" ")
    command = command.split("@")[0].lower()

    if command in ("/start", "/help"):
        setup.sync_commands()
        send(chat_id, HELP_TEXT, MAIN_BUTTONS)
        return
    if command == "/ideas":
        do_list_ideas(chat_id)
        return
    if command == "/idea":
        if arg.strip():
            do_save_idea(chat_id, arg.strip(), deadline)
        else:
            state.set("awaitingIdea", True)
            send(chat_id, "💡 Send the idea as text or a voice note. /cancel to stop.")
        return
    if command == "/status":
        do_status(chat_id)
        return
    if command == "/new" or text.lower() == "new topic":
        session_id, _ = notion.get_session()
        notion.clear_session(session_id)
        state.data.pop("ideaId", None)
        state.save()
        send(chat_id, "🆕 Fresh slate! What do you want to talk about next?")
        return
    if command == "/draft" or text.lower() == "draft it":
        do_draft(chat_id, state, deadline)
        return
    if command == "/drafts":
        do_list_drafts(chat_id)
        return
    if command == "/cancel":
        state.data.pop("awaitingIdea", None)
        state.set("awaitingRevision", None)
        send(chat_id, "OK. Back to interview mode.")
        return
    if command == "/revise":
        target = state.get("currentDraft")
        if not target:
            send(chat_id, "There's no recent draft to revise. Use /drafts and tap ✏️ Revise on one.")
        elif not arg.strip():
            state.set("awaitingRevision", target)
            send(chat_id, "✏️ What should I change?")
        else:
            do_revise(chat_id, target, arg.strip(), state, deadline)
        return

    if not voice and not text:
        return

    def spoken_or_typed() -> str:
        if not voice:
            return text
        return gemini.generate(
            "Transcribe this voice note faithfully. Return only the transcript.",
            "Transcribe.", deadline, media=download_file(voice["file_id"]), max_seconds=40,
        )["text"]

    if state.get("awaitingIdea"):
        state.data.pop("awaitingIdea", None)
        state.save()
        do_save_idea(chat_id, spoken_or_typed(), deadline)
        return

    pending = state.get("awaitingRevision")
    if pending:
        do_revise(chat_id, pending, spoken_or_typed(), state, deadline)
        return

    do_interview(chat_id, text, voice, deadline)


def redact(message: str) -> str:
    for secret in (config.GEMINI_API_KEY, config.TELEGRAM_BOT_TOKEN, config.NOTION_TOKEN, config.GITHUB_TOKEN,
                   config.ANTHROPIC_API_KEY):
        if secret:
            message = message.replace(secret, "***")
    return message


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Visiting the URL (or any health check) makes sure Telegram is pointed here with the secret.
        result = setup.ensure_webhook(self.headers.get("Host"))
        self._json(200, {
            "ok": True,
            "service": "amrz9-blog-automation",
            "mode": "mr-blog-v3",
            "webhook": {"ok": result.get("ok"), "url": result.get("url"), "detail": result.get("description")},
            "missingSettings": config.missing_settings(),
        })

    def do_POST(self):
        # 1. Only Telegram knows the webhook secret. Fail closed when it is not configured.
        secret = self.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if not config.TELEGRAM_WEBHOOK_SECRET or not hmac.compare_digest(
            secret.encode(), config.TELEGRAM_WEBHOOK_SECRET.encode()
        ):
            # Most likely Telegram is still using a webhook registered before the secret existed:
            # re-register (only ever to this bot's own URL). Telegram redelivers the update after.
            setup.ensure_webhook(self.headers.get("Host"))
            self._json(401, {"ok": False})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            update = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            self._json(200, {"ok": True})
            return

        message = update.get("message") or (update.get("callback_query") or {}).get("message") or {}
        chat_id = (message.get("chat") or {}).get("id")

        # 2. Only the owner's chat. TELEGRAM_ALLOWED_CHAT_ID pins it; without it, the first
        #    private chat to message the bot claims it (saved in Notion) and others are ignored.
        if not chat_id or (config.TELEGRAM_ALLOWED_CHAT_ID and str(chat_id) != config.TELEGRAM_ALLOWED_CHAT_ID):
            self._json(200, {"ok": True})
            return

        deadline = Deadline(config.REQUEST_BUDGET_SECONDS)
        try:
            state = notion.BotState()
            if not config.TELEGRAM_ALLOWED_CHAT_ID:
                owner = state.get("ownerChatId")
                if owner and str(owner) != str(chat_id):
                    self._json(200, {"ok": True})
                    return
                if not owner:
                    if (message.get("chat") or {}).get("type") != "private":
                        self._json(200, {"ok": True})
                        return
                    state.set("ownerChatId", chat_id)
                    send(chat_id, "🔒 Mr. Blog is now locked to this chat. Nobody else can use it.")

            # 3. Telegram retries slow webhooks: never process the same update twice.
            update_id = update.get("update_id")
            if update_id is not None:
                if state.seen(update_id):
                    self._json(200, {"ok": True, "duplicate": True})
                    return
                state.mark(update_id)

            if "callback_query" in update:
                handle_callback(update["callback_query"], state, deadline)
            elif "message" in update:
                handle_message(update["message"], state, deadline)
        except Exception as exc:  # report every failure back to the chat
            traceback.print_exc()
            send(chat_id, f"⚠️ <b>Something went wrong:</b>\n<code>{esc(redact(str(exc))[:600])}</code>")

        self._json(200, {"ok": True})

    def _json(self, status: int, body: Dict[str, Any]) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())
