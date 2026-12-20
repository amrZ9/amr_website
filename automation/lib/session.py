"""The current interview lives in a real row of the blog database (Status: Idea), never in a
hidden page: you can see it in Notion's Ideas view, nothing is deleted when you switch topics,
and /ideas lets you pick any of them up again. BotState remembers which row is "current"."""

import datetime
from typing import List, Optional, Tuple

from lib import content, notion

Lines = List[Tuple[str, str]]


def _title_from(text: str) -> str:
    first = content.one_line(text)
    if len(first) <= 70:
        return first or "Untitled interview"
    return first[:68].rsplit(" ", 1)[0] + "…"


def _still_a_chat(state: notion.BotState, page_id: str) -> bool:
    """False once Amr turned the chat's page into a real post (pasted his draft, moved it to Drafts,
    published it). Then a new message starts a new idea, and nothing he says gets added to that post."""
    try:
        status = notion.page_props(notion.get_page(page_id)).get("status")
    except RuntimeError:  # deleted in Notion
        status = "gone"
    if status in (None, "", "Idea"):
        return True
    state.data.pop("session", None)
    state.data.pop("ideaId", None)
    state.save()
    return False


def current(state: notion.BotState) -> Tuple[Optional[str], str]:
    """(page id, transcript Markdown) of the interview in progress, or (None, "")."""
    page_id = state.get("session")
    if not page_id:
        legacy = notion.find_by_slug(notion.SESSION_SLUG)  # interviews started before this change
        if legacy:
            page_id = legacy[0]["id"]
            state.set("session", page_id)
    if not page_id:
        return None, ""
    try:
        if not _still_a_chat(state, page_id):
            return None, ""
        return page_id, notion.read_page_markdown(page_id)
    except RuntimeError:  # deleted in Notion
        state.data.pop("session", None)
        state.save()
        return None, ""


def add(state: notion.BotState, lines: Lines) -> str:
    """Append lines to the current interview, creating its Idea row on the first message."""
    lines = [(speaker, text) for speaker, text in lines if text]
    page_id = state.get("session")
    if page_id and not _still_a_chat(state, page_id):
        page_id = None  # that page became a post: start a new idea instead
    if page_id:
        notion.append_lines(page_id, lines)
        return page_id
    first = next((text for speaker, text in lines if speaker.startswith("Amr")), "")
    blocks = notion.markdown_to_blocks("## Interview") + notion.speaker_blocks(lines)
    page = notion.create_page(_title_from(first), "", "Idea", blocks, icon="🎙",
                              extra={"Priority": "Medium"})
    state.set("session", page["id"])
    return page["id"]


def attach(state: notion.BotState, page_id: str) -> None:
    """Make an existing idea row the current interview."""
    state.data["session"] = page_id
    state.data["ideaId"] = page_id
    state.save()


def detach(state: notion.BotState, drafted: bool = False) -> Optional[str]:
    """Stop the current interview. The row stays in Notion (as an Idea, or Archived once drafted).
    Returns its Notion URL."""
    page_id = state.get("session")
    state.data.pop("session", None)
    state.data.pop("ideaId", None)
    state.save()
    if not page_id:
        return None
    try:
        page = notion.get_page(page_id)
        props = notion.page_props(page)
        if props["slug"] == notion.SESSION_SLUG:  # legacy hidden page: turn it into a normal row
            stamp = datetime.date.today().isoformat()
            notion.update_props(page_id, title=f"🎙 Interview {stamp}", slug="", status="Idea")
        if drafted:
            notion.update_props(page_id, status="Archived")
        return page.get("url")
    except RuntimeError:
        return None
