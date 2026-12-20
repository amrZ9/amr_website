"""Vercel Python function: Mr. Blog, an interviewing ghostwriter on Telegram.

Telegram (text / voice) → interview (Gemini, Claude as backup) → keyword research + web research
→ draft + edit (Claude when configured, else Gemini) → Notion draft → revise / pick title
→ publish to GitHub (content/blog/<slug>.md) → site rebuilds → IndexNow ping.
"""

import hmac
import json
import re
import time
import os
import sys
import traceback
from http.server import BaseHTTPRequestHandler
from typing import Any, Dict, List, Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import claude, config, content, files, gemini, notion, photos, prompts, seo_tools, session, setup, subscribers, writer  # noqa: E402
from lib.tg import Deadline, answer_callback, download_file, esc, send, send_photo, typing  # noqa: E402

MAIN_BUTTONS = [[("✍️ Draft Article", "draft_now"), ("🆕 New Topic", "new_topic")],
                [("📋 Paste notes", "paste")]]
NOTES_DONE = [[("✅ Done, reply to it", "notes_done")]]
LONG_PASTE_CHARS = 3500  # Telegram splits messages at 4096 characters: this is a paste
NOTE_CHUNK = 3000
MAX_NOTES_CHARS = 60000

HELP_TEXT = (
    "<b>Mr. Blog</b>: I interview you, then write the post in your voice.\n\n"
    "1. Send a topic as text or a <b>voice note</b> (or pick a saved idea with /ideas). "
    "I'll ask sharp follow-ups. Photos, screenshots and PDFs work too.\n"
    "   Talked it over with another AI? Tap <b>📋 Paste notes</b> and paste it all (or send a .txt file).\n"
    "   Files to keep? Send any file with \"upload this under the Dune idea\" and I'll put it in Notion.\n"
    "2. Tap <b>✍️ Draft Article</b> when you've said enough. I check what's happening around the topic and send "
    "a one-screen <b>brief</b> (your take, why now, the payoff). Fix it if it's off, then tap <b>✍️ Write it</b>.\n"
    "   I write by your writing guide in Notion (\"✍️ How Mr. Blog writes\"), and learn from your edits.\n"
    "3. Edit in Notion if you like, or use the buttons: <b>✏️ Revise</b> (your changes), <b>🔄 Rewrite</b> "
    "(from scratch), <b>📏 Longer</b> (deeper version), <b>🖼 Photos</b> (pick a cover).\n"
    "4. Tap <b>🚀 Publish</b>, confirm, and it goes live on amrz9.com.\n\n"
    "<b>Wrote it with another AI?</b> Paste the final draft into its Notion page (under my notes is fine), "
    "set it to <b>Draft</b> and send me \"publish\". I review it against the system (SEO, facts, structure, your "
    "writing guide) without touching your words. If something's off, I send a fix list you can paste into "
    "ChatGPT or Claude; put the result back in Notion and tap 🔁 Review again. Once it passes, it goes live.\n\n"
    "<b>Photos:</b> up to 5 per post (the first one leads). Give each a caption in Notion; I only ask you "
    "about photos without one. I size them for the site myself.\n"
    "<b>Social posts:</b> once a post is live, tap 📣 Write social posts if you want LinkedIn/X/WhatsApp text.\n\n"
    "<b>Commands</b>\n"
    "/new: start a new post\n"
    "/drafts: posts waiting to go live\n"
    "/ideas: your saved ideas\n\n"
    "<i>Also there if you need them: /idea (save a thought), /refresh (update an old post), "
    "/subscribers, /status.</i>"
)


# ---------------------------------------------------------------------------
# Messages
# ---------------------------------------------------------------------------

def draft_buttons(page_id: str, title_options: Optional[list] = None):
    rows = [[("👀 Preview", writer.preview_url(page_id))],
            [("🚀 Publish", f"publish:{page_id}"), ("✏️ Revise", f"revise:{page_id}")],
            [("🔄 Rewrite", f"rw:{page_id}"), ("📏 Longer", f"long:{page_id}"), ("🖼 Photos", f"ph:{page_id}")]]
    for idx, option in enumerate((title_options or [])[:2]):
        label = option if len(option) <= 40 else option[:38] + "…"
        rows.append([(f"🔤 {label}", f"t:{idx}:{page_id}")])
    rows.append([("🗄 Archive", f"archive:{page_id}")])
    return rows


def review_buttons(page_id: str, r: Dict[str, Any]):
    rows = [[("👀 Preview", writer.preview_url(page_id))]]
    if r.get("passed"):
        rows.append([("🚀 Publish", f"publish:{page_id}")])
    else:
        rows.append([("🔁 Review again", f"rev:{page_id}")])
    extra = [("🖼 Photos", f"ph:{page_id}")]
    if r.get("links"):
        extra.insert(0, ("🔗 Add the links", f"lnk:{page_id}"))
    rows.append(extra)
    for idx, option in enumerate((r.get("titleOptions") or [])[:2]):
        label = option if len(option) <= 40 else option[:38] + "…"
        rows.append([(f"🔤 {label}", f"t:{idx}:{page_id}")])
    if not r.get("passed"):
        rows.append([("⚠️ Publish anyway", f"byp:{page_id}")])
    return rows


def send_review(chat_id: int, r: Dict[str, Any]) -> None:
    seo = r["seo"]
    must, could = r["must"], r["could"]
    head = (f"✅ <b>Passed my review:</b> {esc(r['title'])}" if r["passed"]
            else f"🛠 <b>Review:</b> {esc(r['title'])}\n<b>{len(must)} thing(s) to fix before it goes live.</b>")
    lines = [head, f"📏 {r['words']} words", ""]
    tidy = []
    if r["tucked"]:
        tidy.append("moved my idea notes into a closed toggle (they won't be published)")
    if r["titleRemoved"]:
        tidy.append("removed a heading that repeated the title")
    if tidy:
        lines += ["🧹 I tidied: " + "; ".join(tidy) + ".", ""]
    if seo.get("locked"):
        lines.append(f"🔒 <b>Keyword (locked):</b> {esc(seo['keyword'])}")
    else:
        lines += [f"🎯 <b>Keyword:</b> {esc(seo['keyword'])}", f"📄 <b>Description:</b> {esc(seo['description'])}",
                  f"🏷 <b>Tags:</b> {esc(', '.join(seo['tags']))}"]
    if must:
        lines += ["", "<b>Must fix:</b>"] + [f"  {i}. {esc(m['problem'])}" for i, m in enumerate(must, 1)]
    if could:
        lines += ["", "<i>Optional:</i>"] + [f"  • {esc(c['problem'])}" for c in could]
    if r["links"]:
        lines += ["", "🔗 I can link these older posts from your text (same words, just the link): "
                  + esc(", ".join(l["title"] or "older post" for l in r["links"]))]
    if must:
        lines += ["", "👇 Next message: the full fix list. Long-press, copy, paste it into ChatGPT or Claude with "
                  "your post, put the result back in Notion, then tap <b>🔁 Review again</b>."]
    send(chat_id, "\n".join(lines), None if must else review_buttons(r["id"], r))
    if must:
        text = r["fixText"]
        for start in range(0, len(text), 3900):
            send(chat_id, esc(text[start:start + 3900]))
        send(chat_id, "When you've pasted the fixed version into Notion:", review_buttons(r["id"], r))


def do_review(chat_id: int, page_id: str, deadline: Deadline, state: notion.BotState,
              then_publish: bool = False) -> Dict[str, Any]:
    send(chat_id, "🧐 Reviewing your post against the system: SEO, facts, structure, your writing guide. "
                  "I don't change your words...")
    result = writer.review_draft(page_id, deadline, progress=lambda m: send(chat_id, m))
    if result["links"]:
        state.set("pendingLinks", {"page": page_id, "links": result["links"]})
    send_review(chat_id, result)
    if result["passed"] and then_publish:
        do_publish(chat_id, page_id, deadline, state)
    return result


def resend_review(chat_id: int, page_id: str, status: Dict[str, Any]) -> None:
    review = status["review"]
    r = {"id": page_id, "passed": False, "links": [], "titleOptions": []}
    send(chat_id, f"🛠 <b>{esc(status['title'])}</b> hasn't changed in Notion since my review, so these "
                  f"{len(review['must'])} thing(s) are still open:\n"
                  + "\n".join(f"  {i}. {esc(m['problem'])}" for i, m in enumerate(review["must"], 1)))
    send(chat_id, esc(writer.fix_list_text(status["title"], status.get("keyword", ""), review["must"], review.get("could", []))))
    send(chat_id, "Paste the fixed version into Notion, then:", review_buttons(page_id, r))


def do_review_again(chat_id: int, page_id: str, deadline: Deadline, state: notion.BotState) -> None:
    status = writer.review_status(page_id)
    if status["ok"]:
        send(chat_id, "✅ This version already passed.", [[("👀 Preview", writer.preview_url(page_id))],
                                                          [("🚀 Publish", f"publish:{page_id}")]])
    elif not status["stale"]:
        resend_review(chat_id, page_id, status)
    else:
        do_review(chat_id, page_id, deadline, state)


def do_bypass_ask(chat_id: int, page_id: str) -> None:
    status = writer.review_status(page_id)
    open_items = len((status.get("review") or {}).get("must", [])) if not status.get("ok") else 0
    send(chat_id, f"⚠️ <b>Publishing anyway skips the system.</b>\n{open_items or 'Some'} thing(s) I flagged stay in "
                  "the live post, and Google and readers see it as it is. Fixing usually takes one round "
                  "with ChatGPT or Claude.\n\nAre you sure?",
         [[("🛠 No, I'll fix them", "noop")],
          [(f"Yes, publish with {open_items or 'the'} issue(s)", f"byp2:{page_id}")]])


def do_bypass(chat_id: int, page_id: str, deadline: Deadline, state: notion.BotState) -> None:
    writer.bypass_review(page_id)
    send(chat_id, "OK, publishing this version as it is. (Noted in Notion that it skipped the review.)")
    do_publish(chat_id, page_id, deadline, state)


def do_add_links(chat_id: int, page_id: str, state: notion.BotState) -> None:
    pending = state.get("pendingLinks") or {}
    if pending.get("page") != page_id:
        send(chat_id, "Those link suggestions expired. Send /drafts and I'll look again.")
        return
    added = writer.apply_links_out(page_id, pending.get("links") or [])
    state.data.pop("pendingLinks", None)
    state.save()
    if added:
        send(chat_id, "🔗 Added links to: " + esc(", ".join(added)) + ". Nothing else changed.",
             [[("👀 Preview", writer.preview_url(page_id))], [("🚀 Publish", f"publish:{page_id}")]])
    else:
        send(chat_id, "I couldn't add those links (the text changed since). Nothing was touched.")


def seo_lines(title: str, meta: Dict[str, Any], body: str) -> str:
    report = content.seo_report(title, meta, body)
    passed = sum(1 for item in report if item["ok"])
    failed = [item["label"] for item in report if not item["ok"]]
    text = f"📊 <b>SEO check:</b> {passed}/{len(report)} passed"
    if failed:
        text += "\n" + "\n".join(f"  ⚠️ {esc(label)}" for label in failed[:6])
    return text


def send_draft_summary(chat_id: int, draft: Dict[str, Any], page: Dict[str, Any],
                       interview_url: Optional[str] = None) -> None:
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
    if interview_url:
        lines.append(f'🎙 <a href="{esc(interview_url)}">Interview transcript</a> (kept in Notion, archived)')
    send(chat_id, "\n".join(lines), draft_buttons(page["id"], draft.get("titleOptions")))


# ---------------------------------------------------------------------------
# Actions
# ---------------------------------------------------------------------------

def do_interview(chat_id: int, text: str, voice: Optional[Dict[str, Any]], state: notion.BotState,
                 deadline: Deadline, attachment: Optional[Dict[str, Any]] = None) -> None:
    typing(chat_id)
    _, transcript = session.current(state)
    if attachment:
        label = "an image" if attachment["kind"] == "photo" else f"a file ({attachment['name']})"
        said = f"[shared {label}] {text}".strip()
        session.add(state, [("Amr", said)])
        data, mime = download_file(attachment["file_id"])
        _, reply = writer.interview_turn(transcript, text, deadline, attachment=(data, attachment.get("mime") or mime))
        session.add(state, [("Mr. Blog", reply)])
        send(chat_id, esc(reply), MAIN_BUTTONS)
        return
    if voice:
        said, reply = writer.interview_turn(transcript, "", deadline, download_file(voice["file_id"]))
        session.add(state, [("Amr", said), ("Mr. Blog", reply)])
        send(chat_id, f"🎙 <i>I heard:</i> {esc(said[:600])}\n\n{esc(reply)}", MAIN_BUTTONS)
        return
    # Save Amr's words first: if the AI call fails, nothing he said is lost.
    session.add(state, [("Amr", text)])
    transcript = f"{transcript}\n\n**Amr:** {text}".strip()
    reply_to_latest(chat_id, transcript, state, deadline)


def reply_to_latest(chat_id: int, transcript: str, state: notion.BotState, deadline: Deadline) -> None:
    """Mr. Blog answers whatever is last in the transcript (also used by 🔁 Try again)."""
    _, reply = writer.interview_turn(transcript, "", deadline)
    session.add(state, [("Mr. Blog", reply)])
    send(chat_id, esc(reply), MAIN_BUTTONS)


def do_retry(chat_id: int, state: notion.BotState, deadline: Deadline) -> None:
    typing(chat_id)
    _, transcript = session.current(state)
    if not transcript.strip():
        send(chat_id, "Nothing to retry. Send me a topic or pick one with /ideas.")
        return
    reply_to_latest(chat_id, transcript, state, deadline)


BRIEF_BUTTONS = [[("✍️ Write it", "write"), ("✏️ Change the brief", "brief_edit")]]


def brief_html(md: str) -> str:
    out = []
    for line in md.splitlines():
        line = esc(line)
        line = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", line)
        out.append("  • " + line[2:] if line.startswith("- ") else line)
    return "\n".join(out)


def do_brief(chat_id: int, state: notion.BotState, deadline: Deadline, note: str = "") -> None:
    """Step 1 of writing: distil everything gathered into a one-screen brief Amr approves."""
    page_id, material = session.current(state)
    if not material.strip():
        send(chat_id, "Send me a topic, a voice note or pasted notes first, then I'll put the brief together.")
        return
    saved_research = writer.last_section(material, writer.RESEARCH_HEADING)
    if note:
        session.add(state, [("Amr (brief note)", note)])
        material = f"{material}\n\n**Amr (brief note):** {note}"
        send(chat_id, "✏️ Updating the brief...")
    else:
        send(chat_id, "📋 Pulling everything together into a brief" + ("" if saved_research else " (checking what's happening around the topic first)") + "...")
    result = writer.make_brief(material, deadline, research=saved_research or None)
    md = writer.brief_markdown(result["brief"])
    blocks = f"{writer.BRIEF_HEADING}\n{md}"
    if result["research"] and not saved_research:
        blocks += f"\n\n{writer.RESEARCH_HEADING}\n{result['research']}"
    notion.append_markdown(page_id, blocks)
    send(chat_id, "📋 <b>The brief</b>\n\n" + brief_html(md)
         + "\n\n<i>Fix anything that's off, or add more material first (just keep sending). "
           "When it's right, tap Write it.</i>", BRIEF_BUTTONS)


def do_draft(chat_id: int, state: notion.BotState, deadline: Deadline) -> None:
    do_brief(chat_id, state, deadline)


def do_write(chat_id: int, state: notion.BotState, deadline: Deadline) -> None:
    """Step 2: write from everything gathered, the approved brief and the writing guide."""
    page_id, transcript = session.current(state)
    if not transcript.strip():
        send(chat_id, "Send me a topic or a voice note first so we can work out your angle.")
        return
    draft = writer.run_draft_pipeline(transcript, deadline, lambda msg: send(chat_id, esc(msg)))
    page = writer.save_draft_to_notion(draft, interview_id=page_id)
    interview_url = session.detach(state, drafted=True)
    state.set("currentDraft", page["id"])
    send_draft_summary(chat_id, draft, page, interview_url)
    offer_photos(chat_id, page["id"], draft, state, deadline)


def do_new_topic(chat_id: int, state: notion.BotState) -> None:
    url = session.detach(state)
    text = "🆕 Fresh slate! Send me your next topic or voice note."
    if url:
        text += f'\n\n💾 The last conversation is saved in Notion under Ideas (<a href="{esc(url)}">open</a>). Pick it up again any time from /ideas.'
    send(chat_id, text)


def do_rewrite(chat_id: int, page_id: str, state: notion.BotState, deadline: Deadline) -> None:
    send(chat_id, "🔄 Writing it again from scratch...")
    result = writer.rewrite_draft(page_id, deadline, lambda msg: send(chat_id, esc(msg)))
    if result["mode"] == "pipeline":
        state.set("currentDraft", result["page"]["id"])
        send_draft_summary(chat_id, result["draft"], result["page"])
        offer_photos(chat_id, result["page"]["id"], result["draft"], state, deadline)
        return
    show_revision(chat_id, result, state, "🔄 <b>Rewritten:</b>")


def offer_photos(chat_id: int, page_id: str, draft: Optional[Dict[str, Any]], state: notion.BotState,
                 deadline: Deadline) -> None:
    """Find free, properly licensed cover photos and let Amr pick one with a tap."""
    if deadline.remaining() < 25:
        send(chat_id, "🖼 Tap <b>🖼 Photos</b> on the draft when you want me to find a cover photo.")
        return
    if draft is None:
        props = notion.page_props(notion.get_page(page_id))
        draft = {**props["meta"], "title": props["title"], "primaryKeyword": props["primaryKeyword"]}
    queries = list(draft.get("imageQueries") or []) + [draft.get("primaryKeyword") or "", draft.get("title") or ""]
    found = photos.search(queries)
    if not found:
        send(chat_id, "🖼 I couldn't find a free photo that fits. You can add your own as the page cover in Notion.")
        return
    state.set("photos", {"page": page_id, "items": found})
    send(chat_id, "🖼 <b>Cover photo options</b> (free to use, credit is added for you). Tap one:")
    for idx, photo in enumerate(found):
        caption = f"{esc(photo['title'])}\n<i>{esc(photo['creator'] or 'unknown')} · {esc(photo['license'])}</i>"
        if not send_photo(chat_id, photo["thumb"], caption, [[("✅ Use as cover", f"cv:{idx}")]]):
            send(chat_id, f'{caption}\n<a href="{esc(photo["source"])}">see photo</a>', [[("✅ Use as cover", f"cv:{idx}")]])


def do_choose_cover(chat_id: int, idx: int, state: notion.BotState) -> None:
    choice = state.get("photos") or {}
    items = choice.get("items") or []
    if idx >= len(items) or not choice.get("page"):
        send(chat_id, "Those photo options expired. Tap 🖼 Photos on the draft to search again.")
        return
    page_id, photo = choice["page"], items[idx]
    notion.set_cover(page_id, photo["url"])
    credit = photos.credit_line(photo)
    previous = choice.get("credit")
    if not (previous and notion.replace_text_in_page(page_id, previous, credit)):
        notion.append_markdown(page_id, credit)
    state.set("photos", {**choice, "credit": credit})
    send(chat_id, "✅ Cover set in Notion. The photo credit its license asks for is at the end of the post.",
         draft_buttons(page_id))


def file_targets(state: notion.BotState) -> List[Dict[str, str]]:
    """Ideas and drafts a file can go to, the current conversation first."""
    targets: List[Dict[str, str]] = []
    current = state.get("session")
    if current:
        try:
            targets.append({"id": current, "title": notion.page_props(notion.get_page(current))["title"]})
        except RuntimeError:
            pass
    for page in notion.list_ideas(limit=15) + notion.recent_drafts(limit=5):
        props = notion.page_props(page)
        if props["id"] not in (t["id"] for t in targets):
            targets.append({"id": props["id"], "title": props["title"]})
    return targets


def do_upload(chat_id: int, att: Dict[str, Any], text: str, state: notion.BotState) -> None:
    """Save a file Amr sent into the idea he named, or ask which one."""
    targets = file_targets(state)
    target = files.pick_target(text, targets, state.get("session"))
    if target:
        save_file(chat_id, att, target, text, state)
        return
    state.set("pendingFile", {**att, "caption": text, "options": [t["id"] for t in targets[:8]],
                              "titles": [t["title"] for t in targets[:8]]})
    rows = []
    for idx, t in enumerate(targets[:8]):
        label = t["title"] if len(t["title"]) <= 44 else t["title"][:42] + "…"
        rows.append([(f"💡 {label}", f"up:{idx}")])
    rows.append([("🆕 Save it as a new idea", "up:new")])
    send(chat_id, f"📎 Where should I save <b>{esc(att['name'])}</b>?", rows)


def do_choose_upload(chat_id: int, choice: str, state: notion.BotState) -> None:
    pending = state.get("pendingFile") or {}
    if not pending.get("file_id"):
        send(chat_id, "That file request expired. Send the file again and tell me where it goes.")
        return
    if choice == "new":
        title = content.one_line(pending.get("caption") or "") or pending["name"]
        page = notion.create_page(title[:120], "", "Idea", [], icon="💡", extra={"Priority": "Medium"})
        target = {"id": page["id"], "title": title[:120]}
    else:
        idx = int(choice)
        options, titles = pending.get("options") or [], pending.get("titles") or []
        if idx >= len(options):
            send(chat_id, "That option expired. Send the file again.")
            return
        target = {"id": options[idx], "title": titles[idx]}
    save_file(chat_id, pending, target, pending.get("caption") or "", state)


def swap_broken_image(chat_id: int, att: Dict[str, Any], pending: Dict[str, Any], state: notion.BotState) -> None:
    typing(chat_id)
    target = pending["images"][0]
    data, guessed = download_file(att["file_id"])
    mime = att.get("mime") if str(att.get("mime") or "").startswith("image/") else (guessed or "image/jpeg")
    try:
        upload_id = notion.upload_file(data, att.get("name") or "photo.jpg", mime)
        notion.replace_image(pending["page"], target["id"], upload_id, target["caption"])
    except RuntimeError as exc:
        print(f"[swap image] {exc}")
        send(chat_id, "⚠️ Notion didn't take that photo. Free Notion workspaces only accept files up to 5 MB. "
                      "Try a smaller version.")
        return
    rest = pending["images"][1:]
    if rest:
        state.set("pendingImages", {**pending, "images": rest})
        send(chat_id, f"✅ Swapped in. Next: <b>{esc(rest[0]['caption'] or 'photo with no caption')}</b> "
                      f"({len(rest)} left).")
        return
    state.data.pop("pendingImages", None)
    state.save()
    send(chat_id, "✅ All photos are fixed in Notion.", [[("🚀 Publish", f"publish:{pending['page']}")]])


def save_file(chat_id: int, att: Dict[str, Any], target: Dict[str, str], caption: str,
              state: notion.BotState) -> None:
    if att.get("size", 0) > files.MAX_BYTES:
        send(chat_id, "⚠️ That file is over 20 MB, and Telegram doesn't let bots download files that big. "
                      "Add it in Notion directly, or send a smaller version.")
        return
    typing(chat_id)
    data, guessed = download_file(att["file_id"])
    mime = att.get("mime") if att.get("mime") not in (None, "", "application/octet-stream") else guessed
    try:
        upload_id = notion.upload_file(data, att["name"], mime or "application/octet-stream")
        notion.attach_file(target["id"], upload_id, mime or "", caption=caption, name=att["name"])
    except RuntimeError as exc:
        print(f"[upload] {exc}")
        hint = (" Free Notion workspaces only accept files up to 5 MB." if len(data) > 5 * 1024 * 1024
                else " Notion may not accept this file type.")
        send(chat_id, f"⚠️ Notion didn't take the file.{hint} You can drag it into the page yourself.")
        return
    state.data.pop("pendingFile", None)
    state.data.pop("lastFile", None)
    state.save()
    send(chat_id, f'📎 Saved <b>{esc(att["name"])}</b> to <b>{esc(target["title"])}</b> in Notion. '
                  f'<a href="{esc(notion.page_url(target["id"]))}">Open it</a>')


def do_start_paste(chat_id: int, state: notion.BotState) -> None:
    state.set("awaitingNotes", 0)
    send(chat_id, "📋 Paste away: chats with other AIs, articles, notes. Send as many messages as you like "
                  "(Telegram splitting a long paste is fine) or a .txt file. Tap ✅ Done when you've sent it all "
                  "and I'll respond to the whole thing.", NOTES_DONE)


def save_notes(chat_id: int, text: str, state: notion.BotState) -> None:
    text = text.strip()[:MAX_NOTES_CHARS]
    chunks = [text[i:i + NOTE_CHUNK] for i in range(0, len(text), NOTE_CHUNK)]
    session.add(state, [("Amr (pasted notes)", chunk) for chunk in chunks])
    count = int(state.get("awaitingNotes") or 0) + 1
    state.set("awaitingNotes", count)
    send(chat_id, f"📥 Got it ({count} {'part' if count == 1 else 'parts'}, saved in Notion). Send more, or tap Done.",
         NOTES_DONE)


def do_notes_done(chat_id: int, state: notion.BotState, deadline: Deadline) -> None:
    count = state.get("awaitingNotes")
    state.data.pop("awaitingNotes", None)
    state.save()
    if not count:
        send(chat_id, "Nothing was pasted. Send me your thoughts any time.", MAIN_BUTTONS)
        return
    typing(chat_id)
    _, transcript = session.current(state)
    reply_to_latest(chat_id, transcript, state, deadline)


def do_longer(chat_id: int, page_id: str, state: notion.BotState, deadline: Deadline) -> None:
    send(chat_id, "📏 Writing a longer, deeper version (this takes a minute or two)...")
    result = writer.revise_draft(page_id, prompts.LONGER_REQUEST, deadline)
    show_revision(chat_id, result, state, "📏 <b>Longer version:</b>")


def do_revise(chat_id: int, page_id: str, request: str, state: notion.BotState, deadline: Deadline) -> None:
    send(chat_id, "✏️ Revising the draft (your Notion edits are kept)...")
    result = writer.revise_draft(page_id, request, deadline)
    show_revision(chat_id, result, state, "✅ <b>Revised:</b>")


def show_revision(chat_id: int, result: Dict[str, Any], state: notion.BotState, heading: str) -> None:
    page = result["page"]
    state.data.pop("awaitingRevision", None)
    state.set("currentDraft", page["id"])
    lines = [
        f"{heading} {esc(result['title'])}",
        f"📏 {content.word_count(result['body'])} words",
        esc(result["summary"]),
        "",
        seo_lines(result["title"], result["meta"], result["body"]),
        "",
        f'🔗 <a href="{esc(page["url"])}">Open in Notion</a> (the previous version is in Notion\'s trash)',
    ]
    send(chat_id, "\n".join(lines), draft_buttons(page["id"], result["meta"].get("titleOptions")))


def ask_next_description(chat_id: int, state: notion.BotState) -> bool:
    """Shows the next photo that needs a description. False when none are left."""
    pending = state.get("awaitingAlts") or {}
    ids = pending.get("ids") or []
    if not ids:
        return False
    page_id = pending["page"]
    images = {img["id"]: img for img in notion.image_blocks(page_id)}  # fresh links (Notion's expire)
    while ids and ids[0] not in images:
        ids.pop(0)
    if not ids:
        return False
    total = pending.get("total", len(ids))
    number = total - len(ids) + 1
    img = images[ids[0]]
    caption = (f"📷 <b>Photo {number} of {total}</b>\nReply with a line about it in your own words: what it shows "
               "and why it's in the post.")
    buttons = [[("⏭ Skip this one", f"alts:{page_id}")], [("🚀 Publish without descriptions", f"pubn:{page_id}")]]
    if not (img["url"] and send_photo(chat_id, img["url"], caption, buttons)):
        send(chat_id, caption + "\n(I couldn't show it here; it's photo " + str(number) + " in the Notion page.)", buttons)
    state.set("awaitingAlts", {**pending, "ids": ids})
    return True


def ask_descriptions(chat_id: int, page_id: str, missing: List[Dict[str, Any]], state: notion.BotState) -> None:
    state.set("awaitingAlts", {"page": page_id, "ids": [m["id"] for m in missing], "total": len(missing)})
    send(chat_id, f"📷 <b>{len(missing)} photo(s) have no description.</b> Google can't see photos, so it reads a short "
                  "description instead. I'll show them one by one: reply to each with a line in your words.")
    ask_next_description(chat_id, state)


def got_description(chat_id: int, text: str, deadline: Deadline, state: notion.BotState, skip: bool = False) -> None:
    pending = state.get("awaitingAlts") or {}
    ids = list(pending.get("ids") or [])
    if not ids:
        return
    page_id = pending["page"]
    if skip:
        writer.skip_descriptions(page_id, ids[:1])
    else:
        writer.save_description(page_id, ids[0], text)
    state.set("awaitingAlts", {**pending, "ids": ids[1:]})
    if ask_next_description(chat_id, state):
        return
    state.data.pop("awaitingAlts", None)
    state.save()
    send(chat_id, "✅ Thanks, all photos are covered.")
    do_publish(chat_id, page_id, deadline, state)


def do_publish(chat_id: int, page_id: str, deadline: Deadline, state: Optional[notion.BotState] = None,
               check_images: bool = True, review: bool = True) -> None:
    """review=False is the morning schedule: nobody is watching, so a failed review holds the post."""
    # The gate: a post goes live only once its current text passed Mr. Blog's review (or Amr overrode it).
    if state is not None:
        status = writer.review_status(page_id)
        if not status["ok"]:
            if not status["stale"]:
                resend_review(chat_id, page_id, status)
                return
            if deadline.remaining() < 200:
                send(chat_id, "I need a few minutes to review this first. Tap to start.",
                     [[("🧐 Review it", f"rev:{page_id}")]])
                return
            result = do_review(chat_id, page_id, deadline, state)
            if not result["passed"]:
                if not review:
                    send(chat_id, "📅 I held this one back instead of publishing it on schedule. Fix the points above "
                                  "and tap 🔁 Review again.")
                return
            if deadline.remaining() < 150:
                send(chat_id, "Passed. Tap Publish to put it live.", [[("🚀 Publish", f"publish:{page_id}")]])
                return
    if check_images and state is not None:
        broken = writer.broken_images(page_id)
        if broken:
            state.set("pendingImages", {"page": page_id, "images": [{"id": b["id"], "caption": b["caption"]} for b in broken]})
            names = "\n".join(f"  {i}. {esc(b['caption'] or 'Photo with no caption')}" for i, b in enumerate(broken, 1))
            send(chat_id, f"🖼 <b>{len(broken)} photo(s) in this post are broken</b> (links from other AI tools expire "
                          f"within minutes):\n{names}\n\nSend me the photo files now, one at a time in this order, "
                          "and I'll swap them into Notion in the same spots. Or publish without them.",
                 [[("🚀 Publish without them", f"pubf:{page_id}")]])
            return
    if state is not None and review:
        missing = writer.missing_descriptions(page_id)
        if missing:
            ask_descriptions(chat_id, page_id, missing, state)
            return
    send(chat_id, "🚀 Publishing...")
    result = writer.publish(page_id, deadline)
    if not result["ok"]:
        problems = "\n".join(f"  • {esc(p)}" for p in result["problems"])
        send(chat_id, f"⛔ <b>Not published.</b> Fix these in Notion, then tap Publish again:\n{problems}",
             [[("🚀 Publish", f"publish:{page_id}")]])
        return
    action = "Updated" if result["updated"] else "Published"
    extra = f"\n🖼 {result['images']} image(s) copied into your site." if result["images"] else ""
    if result.get("droppedImages"):
        extra += (f"\n⚠️ Left out {len(result['droppedImages'])} image(s) whose link no longer works "
                  "(links from other AI tools expire fast). Drag the actual image files into the Notion "
                  "page, then tap Publish again to update the post.")
    send(
        chat_id,
        f"✅ <b>{action}!</b> {esc(result['title'])}\n{esc(result['url'])}\n"
        f"<i>The site rebuilds in about a minute.</i>{extra}",
        [[("📣 Write social posts", f"kit:{page_id}")]],
    )
    if not result["updated"]:
        count = len(subscribers.all_subscribers())
        if subscribers.draft_newsletter(result["title"], result["description"], result["url"]):
            send(chat_id, f"📬 A newsletter draft for your {count} subscriber(s) is waiting in Buttondown. Review and send it there.")
        elif count:
            send(chat_id, f"📬 You have {count} subscriber(s). /subscribers lists them.")
        if state is not None and deadline.remaining() > 110:
            offer_backlinks(chat_id, result, state, deadline)
    # Tell Bing and friends right away (Google picks it up from the sitemap).
    ping = seo_tools.indexnow(result["indexUrls"], deadline, wait_for=result["url"],
                              wait_budget=max(0.0, min(150.0, deadline.remaining() - 30)))
    if ping["ok"]:
        send(chat_id, "📡 Search engines notified (IndexNow: Bing, Yandex and others).")
    else:
        send(chat_id, f"📡 IndexNow ping skipped: {esc(ping['reason'])}. Search engines will still find it via the sitemap.")


def send_seo_result(chat_id: int, page_id: str, seo: Dict[str, Any]) -> None:
    tips = "".join(f"\n  • {esc(t)}" for t in seo["tips"])
    if seo.get("locked"):
        head = (f"🔒 <b>SEO kept as it was</b> ({round(seo['score'] * 100)}%), so Google doesn't have to start over.\n"
                f"Keyword: <b>{esc(seo['keyword'])}</b>")
        tail = (f"\n\n<i>Your edits dropped the keyword from a few useful spots (optional):</i>{tips}" if tips
                else "\nYour edits still fit the keyword. 👍")
        send(chat_id, head + tail, [[("🔍 Pick new SEO", f"seo:{page_id}")]])
        return
    send(chat_id, f"🔍 <b>SEO done</b> ({round(seo['score'] * 100)}%)\n"
                  f"Keyword: <b>{esc(seo['keyword'])}</b>\nDescription: {esc(seo['description'])}\n"
                  f"Tags: {esc(', '.join(seo['tags']))}\n<i>This stays locked once the post is live.</i>"
                  + (f"\n\n<i>Optional tweaks you could make in Notion:</i>{tips}" if tips else ""))


def do_new_seo(chat_id: int, page_id: str, deadline: Deadline) -> None:
    send(chat_id, "🔍 Picking new SEO for this post from its current text...")
    send_seo_result(chat_id, page_id, writer.optimize_seo(page_id, deadline, force=True))
    send(chat_id, "Saved in Notion. Publish to put it live.", [[("👀 Preview", writer.preview_url(page_id))],
                                                              [("🚀 Publish", f"publish:{page_id}")]])


def do_social_posts(chat_id: int, page_id: str, deadline: Deadline) -> None:
    """Social posts only when Amr asks (the 📣 button under a published post)."""
    props = notion.page_props(notion.get_page(page_id))
    if not props.get("slug"):
        send(chat_id, "This post isn't live yet. Publish it first.")
        return
    send(chat_id, "📣 Writing your social posts...")
    url = f"{config.SITE_URL}/blog/{props['slug']}"
    body = notion.read_page_markdown(page_id, lambda u, c, h: u, alts=props["meta"].get("imageAlts"))
    send_distribution_kit(chat_id, {
        "title": props["title"], "description": props.get("description") or "", "body": body, "url": url,
        "tags": props.get("tags") or [],
        "social": str(props["meta"].get("socialPost") or "").replace("[LINK]", url),
    }, deadline)


def send_distribution_kit(chat_id: int, result: Dict[str, Any], deadline: Deadline) -> None:
    """Three ready-to-paste messages: each one is a single long-press to copy."""
    typing(chat_id)
    kit = writer.distribution_kit(result["title"], result["description"], result["body"], result["url"],
                                  deadline, fallback=result.get("social", ""), tags=result.get("tags"))
    if kit["linkedin"]:
        send(chat_id, "💼 <b>LinkedIn</b>")
        send(chat_id, esc(kit["linkedin"]))
    if kit["xThread"]:
        send(chat_id, f"𝕏 <b>X thread</b> ({len(kit['xThread'])} posts, one message each)")
        for tweet in kit["xThread"]:
            send(chat_id, esc(tweet))
    send(chat_id, "💬 <b>WhatsApp / Telegram</b>")
    send(chat_id, esc(kit["share"]))


def do_list_subscribers(chat_id: int) -> None:
    people = subscribers.all_subscribers()
    if not people:
        send(chat_id, "📬 No subscribers yet. The signup box is at the end of every post.")
        return
    lines = [f"📬 <b>{len(people)} subscriber(s)</b>"]
    lines += [f"{esc(p['email'])} · {esc(p.get('date', ''))}" for p in people[-60:]]
    if len(people) > 60:
        lines.append("(showing the latest 60; the full list is in the 📬 row in Notion)")
    send(chat_id, "\n".join(lines))


def offer_backlinks(chat_id: int, result: Dict[str, Any], state: notion.BotState, deadline: Deadline) -> None:
    typing(chat_id)
    edits = writer.suggest_backlinks(result["slug"], result["title"], result["description"], deadline)
    if not edits:
        return
    state.set("backlinks", {"title": result["title"], "edits": edits})
    lines = [f"🔗 <b>Link to it from {len(edits)} older post(s)?</b> Search engines find new posts faster "
             "through links from older ones."]
    for edit in edits:
        lines += ["", f"<b>{esc(edit['title'])}</b>", f"<i>{esc(edit['replace'][:400])}</i>"]
    send(chat_id, "\n".join(lines), [[("✅ Add these links", "bl:yes"), ("Skip", "bl:no")]])


def do_apply_backlinks(chat_id: int, state: notion.BotState) -> None:
    pending = state.get("backlinks") or {}
    state.data.pop("backlinks", None)
    state.save()
    if not pending.get("edits"):
        send(chat_id, "Those link suggestions have expired.")
        return
    result = writer.apply_backlinks(pending["edits"], pending.get("title", "new post"))
    if not result["applied"]:
        send(chat_id, "The older posts changed since I suggested this, so I left them alone.")
        return
    text = "🔗 Linked from: " + esc(", ".join(result["applied"])) + ". The site rebuilds in about a minute."
    if result["notion_missed"]:
        text += ("\n⚠️ I couldn't find the same sentence in Notion for: " + esc(", ".join(result["notion_missed"]))
                 + ". If you republish those from Notion, add the link there too.")
    send(chat_id, text)


def do_list_refreshable(chat_id: int) -> None:
    posts = writer.github.existing_posts(limit=40)
    if not posts:
        send(chat_id, "No published posts yet.")
        return
    oldest = sorted(posts, key=lambda p: p.get("date") or "")[:6]
    rows = []
    for post in oldest:
        slug = post["url"].rstrip("/").rsplit("/", 1)[-1]
        label = post["title"] if len(post["title"]) <= 44 else post["title"][:42] + "…"
        rows.append([(f"🔄 {label}", f"rf:{slug}"[:64])])
    send(chat_id, "🔄 <b>Refresh a post</b> with current facts (oldest first). I'll update it in Notion "
                  "for you to review, then you republish:", rows)


def do_refresh(chat_id: int, slug: str, state: notion.BotState, deadline: Deadline) -> None:
    send(chat_id, f"🔄 Refreshing /blog/{esc(slug)}...")
    result = writer.refresh_post(slug, deadline, lambda msg: send(chat_id, esc(msg)))
    page = result["page"]
    state.set("currentDraft", page["id"])
    lines = [
        f"✅ <b>Refreshed:</b> {esc(result['title'])}",
        esc(result["summary"]),
        "",
        seo_lines(result["title"], result["meta"], result["body"]),
        "",
        "The live post is unchanged until you tap 🚀 Publish. Republishing keeps the original date "
        "and shows an \"Updated\" date.",
        f'🔗 <a href="{esc(page["url"])}">Review in Notion</a>',
    ]
    send(chat_id, "\n".join(lines), draft_buttons(page["id"]))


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
    if state.get("session") and state.get("session") != idea_id:
        session.detach(state)  # the previous conversation stays saved in its own row
    props = notion.page_props(notion.get_page(idea_id))
    session.attach(state, idea_id)
    _, transcript = session.current(state)
    if "## Interview" not in transcript:
        notion.append_markdown(idea_id, "## Interview")
        transcript += "\n\n## Interview"
    resuming = writer.count_exchanges(transcript) > 0
    header = f"🎙 <b>{esc(props['title'])}</b>" + (" (picking up where we left off)" if resuming else "")
    send(chat_id, header)
    reply_to_latest(chat_id, transcript, state, deadline)


def waiting_posts(state: notion.BotState) -> List[Dict[str, Any]]:
    """Posts waiting to go live (Draft or Ready), with their review status. Published posts never show
    here: Amr doesn't edit posts after they go live."""
    items = [{**notion.page_props(page), "live": False} for page in notion.recent_drafts()]
    out = []
    for item in items:
        try:
            status = writer.review_status(item["id"])
        except Exception as exc:
            print(f"[status] {redact(str(exc))[:200]}")
            continue
        out.append({**item, "status": status})
    return out


def do_list_drafts(chat_id: int, deadline: Optional[Deadline] = None,
                   state: Optional[notion.BotState] = None, ping: bool = False) -> None:
    items = waiting_posts(state) if state is not None else [
        {**notion.page_props(p), "live": False, "status": {"ok": False, "stale": True}} for p in notion.recent_drafts()]
    if not items:
        send(chat_id, "Nothing waiting to go live. Send me a topic, or paste a finished post into Notion "
                      "and set it to Draft.")
        return
    if ping and len(items) == 1 and deadline is not None and state is not None:
        do_publish(chat_id, items[0]["id"], deadline, state)  # one post waiting: review it and publish
        return
    for d in items:
        st = d["status"]
        if st["ok"]:
            line = "✅ passed review" if not d["live"] else "✅ ready to update"
        elif not st["stale"]:
            line = f"🛠 {len(st['review']['must'])} thing(s) to fix"
        else:
            line = "✏️ edited since it went live: needs a review" if d["live"] else "🧐 not reviewed yet"
        buttons = [[("👀 Preview", writer.preview_url(d["id"]))],
                   [("🚀 Publish" if st["ok"] else "🧐 Review & publish", f"publish:{d['id']}")]]
        if not d["live"] and not d["meta"].get("handWritten") and d["status"].get("ok"):
            buttons = draft_buttons(d["id"], d["meta"].get("titleOptions"))
        send(chat_id, f'📝 <b>{esc(d["title"])}</b>\n{line}\n<a href="{esc(d["url"])}">Open in Notion</a>', buttons)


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
        do_new_topic(chat_id, state)
    elif data == "retry":
        do_retry(chat_id, state, deadline)
    elif data == "write":
        do_write(chat_id, state, deadline)
    elif data == "brief_edit":
        state.set("awaitingBrief", True)
        send(chat_id, "✏️ What's off? e.g. \"the take is really about X\", \"use my point about Y as the hook\", "
                      "\"my prediction: Z\". Text or a voice note. /cancel to stop.")
    elif data == "paste":
        do_start_paste(chat_id, state)
    elif data == "notes_done":
        do_notes_done(chat_id, state, deadline)
    elif data.startswith("ph:"):
        offer_photos(chat_id, data.split(":", 1)[1], None, state, deadline)
    elif data.startswith("alts:"):
        got_description(chat_id, "", deadline, state, skip=True)
    elif data.startswith("kit:"):
        do_social_posts(chat_id, data.split(":", 1)[1], deadline)
    elif data.startswith("pubn:"):
        page = data.split(":", 1)[1]
        writer.skip_descriptions(page, [m["id"] for m in writer.missing_descriptions(page)])
        state.data.pop("awaitingAlts", None)
        state.save()
        do_publish(chat_id, page, deadline, state)
    elif data.startswith(("rev:", "prep:")):
        do_review_again(chat_id, data.split(":", 1)[1], deadline, state)
    elif data.startswith("byp:"):
        do_bypass_ask(chat_id, data.split(":", 1)[1])
    elif data.startswith("byp2:"):
        do_bypass(chat_id, data.split(":", 1)[1], deadline, state)
    elif data.startswith("lnk:"):
        do_add_links(chat_id, data.split(":", 1)[1], state)
    elif data.startswith("seo:"):
        do_new_seo(chat_id, data.split(":", 1)[1], deadline)
    elif data.startswith("pubf:"):
        state.data.pop("pendingImages", None)
        state.save()
        do_publish(chat_id, data.split(":", 1)[1], deadline, state, check_images=False)
    elif data.startswith("up:"):
        do_choose_upload(chat_id, data.split(":", 1)[1], state)
    elif data.startswith("cv:"):
        do_choose_cover(chat_id, int(data.split(":", 1)[1]), state)
    elif data.startswith("publish:"):
        page_id = data.split(":", 1)[1]
        props = notion.page_props(notion.get_page(page_id))
        slug = content.slugify(props["slug"], fallback=content.slugify(props["title"]))
        send(
            chat_id,
            f"Publish <b>{esc(props['title'])}</b> to {esc(config.SITE_URL)}/blog/{esc(slug)}?\n"
            "It goes live for everyone in about a minute.",
            [[("👀 Preview it first", writer.preview_url(page_id))],
             [("✅ Yes, publish", f"go:{page_id}"), ("Not yet", "noop")]],
        )
    elif data.startswith("go:"):
        do_publish(chat_id, data.split(":", 1)[1], deadline, state)
    elif data == "bl:yes":
        do_apply_backlinks(chat_id, state)
    elif data == "bl:no":
        state.data.pop("backlinks", None)
        state.save()
        send(chat_id, "OK, no links added.")
    elif data.startswith("rf:"):
        do_refresh(chat_id, data.split(":", 1)[1], state, deadline)
    elif data.startswith("idea:"):
        do_start_idea(chat_id, data.split(":", 1)[1], state, deadline)
    elif data.startswith("rw:"):
        do_rewrite(chat_id, data.split(":", 1)[1], state, deadline)
    elif data.startswith("long:"):
        do_longer(chat_id, data.split(":", 1)[1], state, deadline)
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
    if state.get("awaitingAlts") and text and not command.startswith("/") and not voice:
        got_description(chat_id, text, deadline, state)
        return
    if command.startswith("/") and state.get("awaitingAlts"):
        state.data.pop("awaitingAlts", None)
        state.save()
    if command.startswith("/") and (state.get("awaitingIdea") or state.get("awaitingRevision")
                                    or state.get("awaitingBrief") or state.get("awaitingNotes") is not None):
        # A new command cancels any half-finished /idea, revision or paste.
        state.data.pop("awaitingIdea", None)
        state.data.pop("awaitingRevision", None)
        state.data.pop("awaitingNotes", None)
        state.data.pop("awaitingBrief", None)
        state.save()

    if command in ("/start", "/help"):
        setup.sync_commands()
        send(chat_id, HELP_TEXT, MAIN_BUTTONS)
        return
    if command == "/refresh":
        if arg.strip():
            do_refresh(chat_id, arg.strip().rstrip("/").rsplit("/", 1)[-1], state, deadline)
        else:
            do_list_refreshable(chat_id)
        return
    if command == "/subscribers":
        do_list_subscribers(chat_id)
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
        do_new_topic(chat_id, state)
        return
    if command == "/draft" or text.lower() == "draft it":
        do_draft(chat_id, state, deadline)
        return
    if command == "/drafts":
        do_list_drafts(chat_id, deadline, state)
        return
    if command == "/cancel":
        state.data.pop("awaitingIdea", None)
        state.set("awaitingRevision", None)
        send(chat_id, "OK. Back to interview mode.", MAIN_BUTTONS)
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

    # "Hey Mr. Blog, let's publish this": show what's waiting to go live (getting pasted drafts ready).
    if (text and not voice and len(text) <= 60 and re.search(r"\bpublish\b", text.lower())
            and not (state.get("awaitingIdea") or state.get("awaitingRevision") or state.get("awaitingBrief")
                     or state.get("awaitingNotes") is not None)):
        do_list_drafts(chat_id, deadline, state, ping=True)
        return

    # Files to keep with an idea: "upload this under the Dune idea" (as the caption, as a reply to
    # the file, or as the next message after sending it).
    sent_file = files.describe(msg)
    pending_images = state.get("pendingImages") or {}
    if pending_images.get("images") and sent_file and (
            sent_file["kind"] == "photo" or str(sent_file.get("mime") or "").startswith("image/")):
        swap_broken_image(chat_id, sent_file, pending_images, state)
        return
    if files.wants_upload(text):
        target_file = sent_file or files.describe(msg.get("reply_to_message"))
        last = state.get("lastFile") or {}
        if not target_file and last and time.time() - float(last.get("at", 0)) < files.RECENT_FILE_SECONDS:
            target_file = last
        if target_file:
            do_upload(chat_id, target_file, text, state)
            return
    if sent_file and sent_file["kind"] != "voice":
        state.set("lastFile", {**sent_file, "at": time.time()})

    attachment = incoming_attachment(msg)
    pasting = state.get("awaitingNotes") is not None
    if attachment and attachment != "unsupported" and attachment["kind"] == "text":
        if not pasting:
            state.set("awaitingNotes", 0)
        data, _ = download_file(attachment["file_id"])
        save_notes(chat_id, data.decode("utf-8", errors="replace"), state)
        return
    if pasting and text and not attachment:
        save_notes(chat_id, text, state)
        return
    if pasting and voice and not attachment:
        said = gemini.generate("Transcribe this voice note faithfully. Return only the transcript.", "Transcribe.",
                               deadline, media=download_file(voice["file_id"]), max_seconds=40)["text"]
        save_notes(chat_id, said, state)
        return
    if pasting and not state.get("awaitingNotes"):
        # Nothing pasted yet: he moved on, so leave paste mode instead of getting in his way.
        state.data.pop("awaitingNotes", None)
        state.save()
        pasting = False
    if pasting:
        send(chat_id, "I'm collecting your pasted notes right now. Tap ✅ Done so I can reply to them, "
                      "then send that again.", NOTES_DONE)
        return
    if text and not voice and not attachment and len(text) >= LONG_PASTE_CHARS \
            and not (state.get("awaitingIdea") or state.get("awaitingRevision") or state.get("awaitingBrief")):
        # Long text is almost always a paste, and Telegram may have split it: collect, then reply once.
        state.set("awaitingNotes", 0)
        save_notes(chat_id, text, state)
        send(chat_id, "📋 That looks like a long paste, so I'll wait. If Telegram split it, the rest will be "
                      "added too. Tap ✅ Done when it's all in.", NOTES_DONE)
        return
    if attachment == "unsupported":
        do_upload(chat_id, sent_file, text, state)  # can't read it, but can keep it with an idea
        return
    if sent_file and sent_file["kind"] in ("video", "animation", "video_note") and not attachment:
        do_upload(chat_id, sent_file, text, state)  # videos: keep them with an idea
        return
    if attachment and not (state.get("awaitingIdea") or state.get("awaitingRevision")):
        do_interview(chat_id, text, None, state, deadline, attachment=attachment)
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

    if state.get("awaitingBrief"):
        state.data.pop("awaitingBrief", None)
        state.save()
        do_brief(chat_id, state, deadline, note=spoken_or_typed())
        return

    if state.get("awaitingIdea"):
        state.data.pop("awaitingIdea", None)
        state.save()
        do_save_idea(chat_id, spoken_or_typed(), deadline)
        return

    pending = state.get("awaitingRevision")
    if pending:
        do_revise(chat_id, pending, spoken_or_typed(), state, deadline)
        return

    do_interview(chat_id, text, voice, state, deadline)


MAX_ATTACHMENT_BYTES = 15 * 1024 * 1024


def incoming_attachment(msg: Dict[str, Any]):
    """A photo, image file or PDF sent to the bot, or "unsupported" for other files."""
    if msg.get("photo"):
        return {"kind": "photo", "file_id": msg["photo"][-1]["file_id"], "name": "photo"}
    doc = msg.get("document")
    if not doc:
        return None
    mime = str(doc.get("mime_type") or "")
    name = str(doc.get("file_name") or "").lower()
    if (mime in ("text/plain", "text/markdown") or name.endswith((".txt", ".md"))) \
            and int(doc.get("file_size") or 0) <= 2 * 1024 * 1024:
        return {"kind": "text", "file_id": doc["file_id"], "name": doc.get("file_name") or "notes.txt"}
    if (mime.startswith("image/") or mime == "application/pdf") and int(doc.get("file_size") or 0) <= MAX_ATTACHMENT_BYTES:
        return {"kind": "document", "file_id": doc["file_id"], "name": doc.get("file_name") or "file", "mime": mime}
    return "unsupported"


RETRYABLE = ("kit:", "pubn:", "rev:", "byp2:", "seo:", "pubf:", "up:", "draft_now", "idea:", "rf:", "go:", "retry", "rw:", "long:", "notes_done", "ph:", "write")


GITHUB_KEY_HELP = (
    "GitHub turned down my access key (it has expired or been revoked), so I can't publish to your "
    "website. Your draft is safe in Notion. Make a new key and put it in Vercel as GITHUB_TOKEN, then tap "
    "Try again."
)


def failure_message(update: Dict[str, Any], exc: Exception):
    raw = str(exc)
    if raw.startswith("GitHub 401") or "Bad credentials" in raw:
        reason = esc(GITHUB_KEY_HELP)
    elif raw.startswith("GitHub 403") or raw.startswith("GitHub 404"):
        reason = esc(f"GitHub can't find or write to {config.GITHUB_REPO} with my key. Check that "
                     "GITHUB_REPO in Vercel is exactly amrZ9/amr_website, then tap Try again. "
                     "Your draft is safe in Notion.")
    else:
        reason = esc(redact(gemini.friendly(exc)))
    data = (update.get("callback_query") or {}).get("data", "")
    msg = update.get("message") or {}
    text = str(msg.get("text") or msg.get("caption") or "")
    if data and data.startswith(RETRYABLE):
        return f"⚠️ {reason}", [[("🔁 Try again", data)]]
    if "message" in update and text and not text.startswith("/"):
        return (f"⚠️ {reason}\n\nYour message is saved in Notion, so nothing is lost. "
                "Tap Try again in a minute.", [[("🔁 Try again", "retry")]])
    return f"⚠️ {reason}", None


def redact(message: str) -> str:
    for secret in (config.GEMINI_API_KEY, config.TELEGRAM_BOT_TOKEN, config.NOTION_TOKEN, config.GITHUB_TOKEN,
                   config.ANTHROPIC_API_KEY):
        if secret:
            message = message.replace(secret, "***")
    return message


def owner_chat(state: notion.BotState) -> Optional[str]:
    return config.TELEGRAM_ALLOWED_CHAT_ID or state.get("ownerChatId")


def run_daily(deadline: Deadline) -> Dict[str, Any]:
    """Vercel Cron, every morning: publish scheduled posts; on Sundays, send the weekly nudge."""
    from datetime import datetime, timedelta, timezone

    now = datetime.now(timezone(timedelta(hours=2)))  # Cairo
    today = now.date().isoformat()
    state = notion.BotState()
    if state.get("lastDaily") == today:
        return {"skipped": "already ran today"}
    state.set("lastDaily", today)
    chat_id = owner_chat(state)
    if not chat_id:
        return {"skipped": "no owner chat yet"}

    published = 0
    for page in notion.scheduled_ready(today):
        if deadline.remaining() < 120:
            break
        props = notion.page_props(page)
        send(chat_id, f"📅 Scheduled for today: <b>{esc(props['title'])}</b>")
        do_publish(chat_id, props["id"], deadline, state, review=False)
        published += 1

    # Drafts Amr pasted in since yesterday: get them ready and tell him, so he only has to tap Publish.
    prepared = 0
    for page in notion.recent_drafts():
        if deadline.remaining() < 220 or prepared >= 2:
            break
        props = notion.page_props(page)
        try:
            status = writer.review_status(props["id"])
            if not status["ok"] and status["stale"]:
                send(chat_id, f"👋 I spotted a draft you put in Notion: <b>{esc(props['title'])}</b>. Here's my review.")
                do_review(chat_id, props["id"], deadline, state)
                prepared += 1
        except Exception as exc:
            print(f"[daily prepare] {redact(str(exc))[:200]}")

    if now.weekday() == 6 and deadline.remaining() > 30:  # Sunday
        send_weekly_nudge(chat_id)

    # Learn from how Amr edited Mr. Blog's drafts before publishing.
    learned = []
    if deadline.remaining() > 90:
        try:
            learned = writer.learn_from_published(deadline)
        except Exception as exc:  # never let learning break the daily run
            print(f"[learn] failed: {exc}")
    for lesson in learned:
        notes = [f"  • {esc(n)}" for n in lesson["voice"]] + [f'  • Never again: "{esc(b)}"' for b in lesson["banned"]]
        send(chat_id, f"🧠 <b>Learned from your edits to</b> {esc(lesson['title'])}:\n" + "\n".join(notes)
             + "\n\nAdded to your writing guide in Notion. Change it there any time.")
    return {"published": published, "prepared": prepared, "learned": len(learned)}


def send_weekly_nudge(chat_id: Any) -> None:
    posts = github_posts()
    counts = notion.pipeline_counts()
    lines = ["☀️ <b>Your Sunday blog check</b>"]
    if posts:
        latest = posts[0]
        lines.append(f"Last post: {esc(latest['title'])}" + (f" ({esc(latest['date'])})" if latest.get("date") else ""))
    lines.append(f"Pipeline: {counts.get('Idea', 0)} ideas · {counts.get('Draft', 0)} drafts · "
                 f"{counts.get('Ready', 0)} ready")
    buttons = None
    ideas = [notion.page_props(p) for p in notion.list_ideas(limit=1)]
    if ideas:
        lines += ["", f"💡 Best next topic: <b>{esc(ideas[0]['title'])}</b>",
                  "Ten minutes of talking is enough for a draft."]
        buttons = [[("🎙 Interview me on this", f"idea:{ideas[0]['id']}")]]
    send(chat_id, "\n".join(lines), buttons)


def github_posts() -> list:
    try:
        return writer.github.existing_posts(limit=5)
    except Exception:  # the nudge still goes out without it
        return []


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if "cron=daily" in self.path:
            self._cron()
            return
        if "preview=" in self.path:
            self._preview()
            return
        # Visiting the URL (or any health check) makes sure Telegram is pointed here with the secret.
        result = setup.ensure_webhook(self.headers.get("Host"))
        self._json(200, {
            "ok": True,
            "service": "amrz9-blog-automation",
            "mode": "mr-blog-v3",
            "webhook": {"ok": result.get("ok"), "url": result.get("url"), "detail": result.get("description")},
            "missingSettings": config.missing_settings(),
        })

    def _preview(self) -> None:
        """A draft as a post file, for the site's private preview page (amrz9.com/blog/preview/...)."""
        from urllib.parse import parse_qs, urlparse
        query = parse_qs(urlparse(self.path).query)
        page_id = re.sub(r"[^0-9a-f]", "", (query.get("preview") or [""])[0].lower())[:32]
        key = (query.get("key") or [""])[0]
        if len(page_id) != 32 or not hmac.compare_digest(key.encode(), writer.preview_key(page_id).encode()):
            self.send_response(403)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        try:
            body = writer.preview_file(page_id).encode("utf-8")
        except Exception as exc:
            print(f"[preview] {redact(str(exc))[:200]}")
            self._json(404, {"ok": False})
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/markdown; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        # The preview page on the site loads this in the browser; the key keeps it private.
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _cron(self) -> None:
        auth = self.headers.get("Authorization", "")
        if config.CRON_SECRET:
            allowed = hmac.compare_digest(auth.encode(), f"Bearer {config.CRON_SECRET}".encode())
        else:
            # Without CRON_SECRET, accept Vercel's cron agent; running at most once a day limits abuse.
            allowed = self.headers.get("User-Agent", "").startswith("vercel-cron")
        if not allowed:
            self._json(401, {"ok": False})
            return
        try:
            result = run_daily(Deadline(config.REQUEST_BUDGET_SECONDS))
        except Exception as exc:
            traceback.print_exc()
            result = {"error": redact(str(exc))[:200]}
        self._json(200, {"ok": True, **result})

    def do_OPTIONS(self):
        # CORS preflight for the blog's subscribe form.
        self.send_response(204)
        self._cors()
        self.end_headers()

    def _cors(self) -> None:
        origin = self.headers.get("Origin", "")
        if origin in subscribers.allowed_origins():
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Access-Control-Max-Age", "86400")

    def _subscribe(self) -> None:
        try:
            length = min(int(self.headers.get("Content-Length", "0")), 4096)
            data = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            data = {}
        if not isinstance(data, dict):
            data = {}
        ip = (self.headers.get("X-Forwarded-For") or "").split(",")[0].strip() or "?"
        if data.get("website"):  # honeypot field: only bots fill it
            self._json(200, {"ok": True}, cors=True)
            return
        if self.headers.get("Origin", "") not in subscribers.allowed_origins() or subscribers.rate_limited(ip):
            self._json(429, {"ok": False, "error": "Too many attempts. Try again later."}, cors=True)
            return
        try:
            result = subscribers.add(str(data.get("email") or ""), str(data.get("source") or ""))
        except Exception:  # never leak internals to the public form
            traceback.print_exc()
            self._json(500, {"ok": False, "error": "Something went wrong. Please try again."}, cors=True)
            return
        if result.get("new"):
            owner = config.TELEGRAM_ALLOWED_CHAT_ID or notion.BotState().get("ownerChatId")
            if owner:
                send(owner, f"📬 New subscriber ({result['count']} total) from {esc(data.get('source') or 'the blog')}")
        status = 200 if result["ok"] else 400
        self._json(status, {"ok": result["ok"], "error": result.get("error")}, cors=True)

    def do_POST(self):
        # The blog's form posts to /api/telegram?action=subscribe (same function, no extra routing).
        if "action=subscribe" in self.path or self.path.split("?")[0].rstrip("/").endswith("/subscribe"):
            self._subscribe()
            return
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
        except Exception as exc:  # report every failure back to the chat, with a way to retry
            traceback.print_exc()
            send(chat_id, *failure_message(update, exc))

        self._json(200, {"ok": True})

    def _json(self, status: int, body: Dict[str, Any], cors: bool = False) -> None:
        self.send_response(status)
        if cors:
            self._cors()
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())
