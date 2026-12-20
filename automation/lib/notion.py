"""Notion: interview sessions, bot state, drafts, and Markdown <-> Notion blocks.

Formatting survives the round trip in both directions: bold, italic, strikethrough,
inline code, links, headings, quotes, callouts, nested lists, to-dos, code blocks,
tables, dividers, toggles and images.
"""

import json
import re
from typing import Any, Callable, Dict, List, Optional, Tuple

import requests

from lib import config

API = "https://api.notion.com/v1"
TEXT_LIMIT = 2000  # Notion's limit per rich-text item
APPEND_LIMIT = 100  # Notion's limit of blocks per request
SESSION_SLUG = "_active_interview_session"
STATE_SLUG = "_bot_state"

NOTION_LANGUAGES = {
    "bash", "c", "c++", "c#", "css", "diff", "docker", "go", "graphql", "html", "java", "javascript",
    "json", "kotlin", "markdown", "php", "plain text", "python", "ruby", "rust", "shell", "sql",
    "swift", "typescript", "yaml", "xml",
}
LANGUAGE_ALIASES = {
    "js": "javascript", "ts": "typescript", "py": "python", "sh": "shell", "zsh": "shell",
    "yml": "yaml", "cpp": "c++", "csharp": "c#", "md": "markdown", "text": "plain text", "": "plain text",
}


def _headers() -> Dict[str, str]:
    return {
        "Authorization": f"Bearer {config.NOTION_TOKEN}",
        "Content-Type": "application/json",
        "Notion-Version": "2022-06-28",
    }


def _request(method: str, path: str, **kwargs: Any) -> Dict[str, Any]:
    resp = requests.request(method, f"{API}{path}", headers=_headers(), timeout=kwargs.pop("timeout", 20), **kwargs)
    if not resp.ok:
        raise RuntimeError(f"Notion {resp.status_code}: {resp.text[:250]}")
    return resp.json()


# ---------------------------------------------------------------------------
# Inline Markdown <-> Notion rich text
# ---------------------------------------------------------------------------

INLINE_RE = re.compile(
    r"(?P<code>`[^`]+`)"
    r"|(?P<link>\[(?P<label>[^\]]+)\]\((?P<url>[^)\s]+)\))"
    r"|(?P<bold>\*\*(?P<bold_inner>.+?)\*\*)"
    r"|(?P<strike>~~(?P<strike_inner>.+?)~~)"
    r"|(?P<italic>(?<![*\w])\*(?P<italic_inner>[^*\s][^*]*?)\*(?!\*)|(?<!\w)_(?P<italic_u>[^_\s][^_]*?)_(?!\w))"
)


def _absolute_url(url: str) -> Optional[str]:
    if url.startswith("/"):
        return f"{config.SITE_URL}{url}"
    if re.match(r"^(https?://|mailto:)", url, flags=re.IGNORECASE):
        return url
    return None


def _text_item(content: str, ann: Dict[str, bool], url: Optional[str] = None) -> List[Dict[str, Any]]:
    items = []
    for start in range(0, len(content), TEXT_LIMIT):
        item: Dict[str, Any] = {"type": "text", "text": {"content": content[start : start + TEXT_LIMIT]}}
        if url:
            item["text"]["link"] = {"url": url}
        active = {k: v for k, v in ann.items() if v}
        if active:
            item["annotations"] = active
        items.append(item)
    return items


def md_inline_to_rich(text: str, ann: Optional[Dict[str, bool]] = None) -> List[Dict[str, Any]]:
    ann = ann or {}
    out: List[Dict[str, Any]] = []
    pos = 0
    for match in INLINE_RE.finditer(text):
        if match.start() > pos:
            out += _text_item(text[pos : match.start()], ann)
        if match.group("code"):
            out += _text_item(match.group("code")[1:-1], {**ann, "code": True})
        elif match.group("link"):
            url = _absolute_url(match.group("url"))
            label_items = md_inline_to_rich(match.group("label"), ann)
            for item in label_items:
                if url:
                    item["text"]["link"] = {"url": url}
            out += label_items
        elif match.group("bold"):
            out += md_inline_to_rich(match.group("bold_inner"), {**ann, "bold": True})
        elif match.group("strike"):
            out += md_inline_to_rich(match.group("strike_inner"), {**ann, "strikethrough": True})
        else:
            inner = match.group("italic_inner") or match.group("italic_u")
            out += md_inline_to_rich(inner, {**ann, "italic": True})
        pos = match.end()
    if pos < len(text):
        out += _text_item(text[pos:], ann)
    return out[:100]


def _site_relative(url: str) -> str:
    for prefix in (config.SITE_URL, config.SITE_URL.replace("://www.", "://")):
        if url.startswith(prefix + "/"):
            return url[len(prefix) :]
    # A link typed as "/about" in Notion comes back as a Notion address (app.notion.com/about).
    # It was meant for the website; real links to Notion pages carry a 32-character page id.
    m = re.match(r"https?://(?:www\.|app\.)?notion\.(?:so|com)(/[^?#]*)?([?#].*)?$", url)
    if m and not re.search(r"[0-9a-f]{32}", (m.group(1) or "").replace("-", "")):
        return (m.group(1) or "/") + (m.group(2) or "")
    return url


def plain_caption(rich: List[Dict[str, Any]]) -> str:
    """A photo caption as plain words: bold/italic marks from Notion never show up as ** on the site."""
    text = "".join(item.get("plain_text", "") for item in rich)
    return re.sub(r"\s+", " ", text.replace("[", "(").replace("]", ")")).strip()


def rich_to_md(rich: List[Dict[str, Any]]) -> str:
    out = []
    for item in rich:
        text = item.get("plain_text", "")
        if not text:
            continue
        ann = item.get("annotations") or {}
        href = item.get("href") or ((item.get("text") or {}).get("link") or {}).get("url")
        if ann.get("code"):
            text = f"`{text}`"
        else:
            # Keep surrounding spaces outside the markers so Markdown stays valid.
            lead = text[: len(text) - len(text.lstrip())]
            trail = text[len(text.rstrip()) :]
            core = text.strip()
            if core:
                if ann.get("bold"):
                    core = f"**{core}**"
                if ann.get("italic"):
                    core = f"*{core}*"
                if ann.get("strikethrough"):
                    core = f"~~{core}~~"
            text = f"{lead}{core}{trail}"
        if href:
            text = f"[{text}]({_site_relative(href)})"
        out.append(text)
    return "".join(out)


# ---------------------------------------------------------------------------
# Markdown -> Notion blocks
# ---------------------------------------------------------------------------

LIST_RE = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")
TABLE_SEP_RE = re.compile(r"^\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?$")


def _block(kind: str, **content: Any) -> Dict[str, Any]:
    return {"object": "block", "type": kind, kind: content}


def _indent(line: str) -> int:
    return len(line.replace("\t", "    ")) - len(line.replace("\t", "    ").lstrip(" "))


def _table_cells(line: str) -> List[str]:
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def _list_blocks(lines: List[str], start: int, depth: int = 0) -> Tuple[List[Dict[str, Any]], int]:
    base = _indent(lines[start])
    blocks: List[Dict[str, Any]] = []
    i = start
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            if i + 1 < len(lines) and LIST_RE.match(lines[i + 1]) and _indent(lines[i + 1]) >= base:
                i += 1
                continue
            break
        m = LIST_RE.match(line)
        if not m or _indent(line) < base:
            break
        if _indent(line) > base:
            children, i = _list_blocks(lines, i, depth + 1)
            if blocks and depth < 1:  # Notion accepts two levels of nesting per request
                kind = blocks[-1]["type"]
                blocks[-1][kind].setdefault("children", []).extend(children)
            else:
                blocks.extend(children)
            continue
        text = m.group(3)
        todo = re.match(r"^\[([ xX])\]\s+(.*)$", text)
        if todo:
            blocks.append(_block("to_do", rich_text=md_inline_to_rich(todo.group(2)), checked=bool(todo.group(1).strip())))
        elif m.group(2)[0].isdigit():
            blocks.append(_block("numbered_list_item", rich_text=md_inline_to_rich(text)))
        else:
            blocks.append(_block("bulleted_list_item", rich_text=md_inline_to_rich(text)))
        i += 1
    return blocks, i


def markdown_to_blocks(md: str) -> List[Dict[str, Any]]:
    lines = md.replace("\r\n", "\n").split("\n")
    blocks: List[Dict[str, Any]] = []
    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.strip()
        if not line:
            i += 1
            continue

        fence = re.match(r"^(```|~~~)\s*([\w+#-]*)\s*$", line)
        if fence:
            code: List[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(fence.group(1)):
                code.append(lines[i])
                i += 1
            i += 1
            lang = fence.group(2).lower()
            lang = LANGUAGE_ALIASES.get(lang, lang)
            blocks.append(_block(
                "code",
                rich_text=_text_item("\n".join(code), {}),
                language=lang if lang in NOTION_LANGUAGES else "plain text",
            ))
            continue

        if re.fullmatch(r"(-{3,}|\*{3,}|_{3,})", line):
            blocks.append(_block("divider"))
            i += 1
            continue

        heading = re.match(r"^(#{1,6})\s+(.+?)\s*#*$", line)
        if heading:
            kind = "heading_2" if len(heading.group(1)) <= 2 else "heading_3"
            blocks.append(_block(kind, rich_text=md_inline_to_rich(heading.group(2))))
            i += 1
            continue

        image = re.fullmatch(r"!\[([^\]]*)\]\(([^)\s]+)\)", line)
        if image:
            url = _absolute_url(image.group(2))
            if url and url.startswith("http"):
                caption = md_inline_to_rich(image.group(1)) if image.group(1) else []
                blocks.append(_block("image", type="external", external={"url": url}, caption=caption))
            i += 1
            continue

        if "|" in line and i + 1 < len(lines) and TABLE_SEP_RE.match(lines[i + 1].strip()):
            header = _table_cells(line)
            rows = [header]
            i += 2
            while i < len(lines) and lines[i].strip() and "|" in lines[i]:
                rows.append(_table_cells(lines[i]))
                i += 1
            width = len(header)
            blocks.append(_block(
                "table",
                table_width=width,
                has_column_header=True,
                has_row_header=False,
                children=[
                    _block("table_row", cells=[md_inline_to_rich(row[c]) if c < len(row) else [] for c in range(width)])
                    for row in rows[:99]
                ],
            ))
            continue

        if line.startswith(">"):
            quote: List[str] = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            blocks.append(_block("quote", rich_text=md_inline_to_rich(" ".join(q for q in quote if q))))
            continue

        if LIST_RE.match(raw):
            list_blocks, i = _list_blocks(lines, i)
            blocks.extend(list_blocks)
            continue

        para: List[str] = []
        while (
            i < len(lines)
            and lines[i].strip()
            and not re.match(r"^(#{1,6}\s|>|```|~~~|!\[)", lines[i].strip())
            and not LIST_RE.match(lines[i])
            and not re.fullmatch(r"(-{3,}|\*{3,}|_{3,})", lines[i].strip())
        ):
            para.append(lines[i].strip())
            i += 1
        if not para:
            para, i = [line], i + 1
        blocks.append(_block("paragraph", rich_text=md_inline_to_rich(" ".join(para))))
    return blocks


# ---------------------------------------------------------------------------
# Notion blocks -> Markdown
# ---------------------------------------------------------------------------

# Returns the image's new URL, or None to leave the image out.
ImageHandler = Callable[[str, str, bool], Optional[str]]


def list_children(block_id: str) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    cursor = None
    while True:
        query = f"?page_size=100" + (f"&start_cursor={cursor}" if cursor else "")
        data = _request("GET", f"/blocks/{block_id}/children{query}")
        results.extend(data.get("results", []))
        if not data.get("has_more"):
            return results
        cursor = data.get("next_cursor")


NOTES_TOGGLE = "💡 Mr. Blog's notes"
NOTES_TOGGLE_TITLE = f"{NOTES_TOGGLE} (not published)"

# Sections Mr. Blog writes on idea and interview pages. When Amr pastes his finished post into the
# same page, these get tucked into a toggle so they never end up in the post.
_SPEAKERS = ("Amr:", "Mr. Blog:", "Amr (pasted notes):")
_BRIEF_LABELS = ("The take:", "Why now:", "Your personal thread:", "For newcomers:", "Fresh angle:",
                 "The other side:", "The payoff:", "Best material:", "Already said everywhere",
                 "Title ideas:", "⚠️ Weak spot:")
_BOT_HEADINGS = ("Working Angle", "Raw note", "Questions to Explore with Mr. Blog", "Interview",
                 "Brief", "Research notes")


def _block_plain(block: Dict[str, Any]) -> str:
    data = block.get(block.get("type", "")) or {}
    return "".join(t.get("plain_text", "") for t in data.get("rich_text", [])).strip()


def _is_heading(block: Dict[str, Any]) -> bool:
    return block.get("type") in ("heading_1", "heading_2", "heading_3")


def bot_note_blocks(blocks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """The run of Mr. Blog's own sections at the top of a page (idea card, interview, brief)."""
    picked: List[Dict[str, Any]] = []
    i = 0
    while i < len(blocks):
        block = blocks[i]
        kind = block.get("type")
        text = _block_plain(block)
        if kind == "paragraph" and not text and not block.get("has_children"):
            picked.append(block)  # empty line between sections
            i += 1
            continue
        if not (_is_heading(block) and text in _BOT_HEADINGS):
            break
        picked.append(block)
        i += 1
        section = []
        while i < len(blocks) and not _is_heading(blocks[i]):
            nxt, ntext = blocks[i], _block_plain(blocks[i])
            nkind = nxt.get("type")
            if text == "Interview":
                ok = nkind == "paragraph" and (ntext.startswith(_SPEAKERS) or not ntext)
            elif text == "Brief":
                ok = (nkind == "paragraph" and (ntext.startswith(_BRIEF_LABELS) or not ntext)) or nkind == "bulleted_list_item"
            elif text in ("Questions to Explore with Mr. Blog", "Research notes"):
                ok = nkind in ("bulleted_list_item", "numbered_list_item") or (nkind == "paragraph" and not ntext)
            else:  # Working Angle, Raw note: their paragraphs, but never swallow the post's opening
                ok = nkind == "paragraph"
            if not ok:
                break
            section.append(nxt)
            i += 1
        if text in ("Working Angle", "Raw note") and section:
            later = blocks[i] if i < len(blocks) else None
            if not (later and _is_heading(later) and _block_plain(later) in _BOT_HEADINGS):
                # The post starts right after this note: keep only the note's first paragraph.
                i -= len(section) - 1
                section = section[:1]
        picked.extend(section)
    while picked and picked[-1].get("type") == "paragraph" and not _block_plain(picked[-1]):
        picked.pop()
    return picked if any(_is_heading(b) for b in picked) else []


def tuck_bot_notes(page_id: str) -> int:
    """Moves Mr. Blog's notes at the top of a page into one closed toggle. Returns blocks moved."""
    blocks = list_children(page_id)
    notes = bot_note_blocks(blocks)
    if not notes:
        return 0
    md = blocks_to_markdown(notes)
    children = []
    for block in markdown_to_blocks(md)[:90]:
        data = block.get(block["type"]) or {}
        data.pop("children", None)  # Notion takes only two levels of nesting in one request
        children.append(block)
    toggle = _block("toggle", rich_text=_text_item(NOTES_TOGGLE_TITLE, {"italic": True}), children=children)
    _request("PATCH", f"/blocks/{page_id}/children", json={"children": [toggle], "after": notes[-1]["id"]})
    for block in notes:
        _request("DELETE", f"/blocks/{block['id']}")
    return len(notes)


def remove_title_heading(page_id: str, title: str) -> bool:
    """Deletes a heading at the top of the post that only repeats the title (common in pasted text)."""
    same = lambda a, b: re.sub(r"[^a-z0-9]", "", a.lower()) == re.sub(r"[^a-z0-9]", "", b.lower())
    for block in list_children(page_id)[:4]:
        if block.get("type") == "toggle" and _block_plain(block).startswith(NOTES_TOGGLE):
            continue
        if block.get("type") == "paragraph" and not _block_plain(block):
            continue
        if _is_heading(block) and same(_block_plain(block), title):
            _request("DELETE", f"/blocks/{block['id']}")
            return True
        return False
    return False


def blocks_to_markdown(
    blocks: List[Dict[str, Any]],
    image_handler: Optional[ImageHandler] = None,
    depth: int = 0,
    alts: Optional[Dict[str, str]] = None,
) -> str:
    """alts: photo descriptions Amr wrote, by image block id (for Google; the caption still shows)."""
    out: List[str] = []
    numbered = 0
    pad = "   " * depth

    for block in blocks:
        kind = block.get("type", "")
        data = block.get(kind) or {}
        rich = data.get("rich_text", [])
        text = rich_to_md(rich).strip()
        if kind == "toggle" and _block_plain(block).startswith(NOTES_TOGGLE):
            continue  # Mr. Blog's own notes on the page: never part of the post
        children: List[Dict[str, Any]] = []
        if block.get("has_children") and depth < 3 and kind not in ("child_page", "child_database"):
            children = list_children(block["id"])

        numbered = numbered + 1 if kind == "numbered_list_item" else 0
        piece: Optional[str] = None

        if kind == "paragraph":
            piece = text
        elif kind == "heading_1" or kind == "heading_2":
            piece = f"## {text}"
        elif kind == "heading_3":
            piece = f"### {text}"
        elif kind == "quote":
            # Every line stays inside the quote (a quote with its "— Name" attribution on its own line).
            piece = "\n".join(f"> {ln}" if ln.strip() else ">" for ln in text.split("\n"))
        elif kind == "callout":
            body = text
            if children:
                body = (body + " " + blocks_to_markdown(children, image_handler, alts=alts).replace("\n\n", " ")).strip()
                children = []
            piece = f"> {body}"
        elif kind == "bulleted_list_item":
            piece = f"{pad}- {text}"
        elif kind == "numbered_list_item":
            piece = f"{pad}{numbered}. {text}"
        elif kind == "to_do":
            piece = f"{pad}- [{'x' if data.get('checked') else ' '}] {text}"
        elif kind == "toggle":
            piece = f"**{text}**" if text else None
        elif kind == "divider":
            piece = "---"
        elif kind == "code":
            lang = data.get("language", "")
            lang = "" if lang == "plain text" else lang
            code = "".join(r.get("plain_text", "") for r in rich)
            piece = f"```{lang}\n{code}\n```"
        elif kind == "image":
            caption = plain_caption(data.get("caption", []))
            hosted = data.get("type") == "file"
            url = (data.get("file") or {}).get("url") if hosted else (data.get("external") or {}).get("url")
            if url:
                final = image_handler(url, caption, hosted) if image_handler else (None if hosted else url)
                if final:
                    alt = (alts or {}).get(block.get("id", ""))
                    if alt:
                        # ![description](url "caption"): description for Google, caption shown on the page.
                        alt = re.sub(r"[\[\]\n]", " ", alt).strip()
                        piece = f'![{alt}]({final} "{caption.replace(chr(34), "”")}")'
                    else:
                        piece = f"![{caption}]({final})"
        elif kind == "table":
            rows = [
                [rich_to_md(cell).strip().replace("|", "\\|") for cell in (row.get("table_row") or {}).get("cells", [])]
                for row in children
            ]
            children = []
            if rows:
                width = max(len(r) for r in rows)
                rows = [r + [""] * (width - len(r)) for r in rows]
                lines = ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * width]
                lines += ["| " + " | ".join(r) + " |" for r in rows[1:]]
                piece = "\n".join(lines)
        elif kind in ("bookmark", "embed", "link_preview"):
            url = data.get("url", "")
            caption = rich_to_md(data.get("caption", [])).strip() or url
            piece = f"[{caption}]({url})" if url else None
        elif kind in ("column_list", "column", "synced_block"):
            piece = None  # children are rendered below

        if piece:
            out.append(piece)
        if children:
            nested_depth = depth + 1 if kind in ("bulleted_list_item", "numbered_list_item", "to_do") else depth
            nested = blocks_to_markdown(children, image_handler, nested_depth, alts)
            if nested:
                if kind in ("bulleted_list_item", "numbered_list_item", "to_do"):
                    out[-1] = out[-1] + "\n" + nested
                else:
                    out.append(nested)

    # List items sit on consecutive lines; everything else is separated by a blank line.
    joined: List[str] = []
    list_line = re.compile(r"^\s*(- |\d+\. )")
    for piece in out:
        if joined and list_line.match(piece) and list_line.match(joined[-1].split("\n")[-1]):
            joined[-1] += "\n" + piece
        else:
            joined.append(piece)
    return "\n\n".join(joined)


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

def _rich_property(text: str) -> Dict[str, Any]:
    return {"rich_text": _text_item(text, {})[:100]}


def _plain(prop: Dict[str, Any]) -> str:
    items = prop.get("title") or prop.get("rich_text") or []
    return "".join(t.get("plain_text", "") for t in items)


def page_props(page: Dict[str, Any]) -> Dict[str, Any]:
    props = page.get("properties", {})
    meta_raw = _plain(props.get("Meta JSON", {}))
    try:
        meta = json.loads(meta_raw) if meta_raw else {}
    except json.JSONDecodeError:
        meta = {}
    cover = page.get("cover") or {}
    cover_url = (cover.get("file") or {}).get("url") or (cover.get("external") or {}).get("url")
    return {
        "id": page["id"],
        "url": page.get("url", ""),
        "title": _plain(props.get("Title", {})),
        "slug": _plain(props.get("Slug", {})),
        "status": ((props.get("Status") or {}).get("select") or {}).get("name", ""),
        "primaryKeyword": _plain(props.get("Primary Keyword", {})),
        "cluster": _plain(props.get("Cluster", {})),
        "description": _plain(props.get("Description", {})),
        "tags": [o.get("name", "") for o in (props.get("Tags") or {}).get("multi_select", []) or []],
        "contentType": ((props.get("Content Type") or {}).get("select") or {}).get("name", ""),
        "meta": meta,
        "cover": {"url": cover_url, "hosted": cover.get("type") == "file"} if cover_url else None,
    }


def get_page(page_id: str) -> Dict[str, Any]:
    return _request("GET", f"/pages/{page_id}")


def read_page_markdown(page_id: str, image_handler: Optional[ImageHandler] = None,
                       alts: Optional[Dict[str, str]] = None) -> str:
    return blocks_to_markdown(list_children(page_id), image_handler, alts=alts)


def _append_blocks(page_id: str, blocks: List[Dict[str, Any]]) -> None:
    for start in range(0, len(blocks), APPEND_LIMIT):
        _request("PATCH", f"/blocks/{page_id}/children", json={"children": blocks[start : start + APPEND_LIMIT]})


_SCHEMA: Optional[Dict[str, str]] = None


def schema() -> Dict[str, str]:
    """Property name -> type for the blog database, cached per process. Optional columns
    (Tags, Words, Live URL...) are only written when they exist, so an older database works."""
    global _SCHEMA
    if _SCHEMA is None:
        try:
            db = _request("GET", f"/databases/{config.NOTION_DATABASE_ID}")
            _SCHEMA = {name: prop.get("type", "") for name, prop in db.get("properties", {}).items()}
        except RuntimeError as exc:
            print(f"[notion] schema lookup failed: {exc}")
            return {}
    return _SCHEMA


def extra_properties(values: Dict[str, Any]) -> Dict[str, Any]:
    """Build Notion property payloads for the optional columns, skipping missing ones and empty values."""
    known = schema()
    out: Dict[str, Any] = {}
    for name, value in values.items():
        kind = known.get(name)
        if not kind or value in (None, "", []):
            continue
        if kind == "rich_text":
            out[name] = _rich_property(str(value)[:2000])
        elif kind == "number":
            out[name] = {"number": value}
        elif kind == "url":
            out[name] = {"url": str(value)}
        elif kind == "date":
            out[name] = {"date": {"start": str(value)}}
        elif kind == "select":
            out[name] = {"select": {"name": str(value).replace(",", " ")[:100]}}
        elif kind == "multi_select":
            items = value if isinstance(value, list) else [value]
            names = []
            for item in items:
                clean = str(item).replace(",", " ").strip()[:100]
                if clean and clean not in names:
                    names.append(clean)
            out[name] = {"multi_select": [{"name": n} for n in names[:10]]}
    return out


def create_page(
    title: str,
    slug: str,
    status: str,
    body_blocks: List[Dict[str, Any]],
    *,
    primary_keyword: str = "",
    cluster: str = "",
    meta: Optional[Dict[str, Any]] = None,
    icon: Optional[str] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    properties: Dict[str, Any] = {
        "Title": {"title": _text_item(title[:2000], {})},
        "Slug": _rich_property(slug),
        "Status": {"select": {"name": status}},
        "Primary Keyword": _rich_property(primary_keyword),
        "Cluster": _rich_property(cluster),
    }
    if meta is not None:
        properties["Meta JSON"] = _rich_property(json.dumps(meta, ensure_ascii=False))
    if extra:
        properties.update(extra_properties(extra))
    payload: Dict[str, Any] = {
        "parent": {"database_id": config.NOTION_DATABASE_ID},
        "properties": properties,
        "children": body_blocks[:APPEND_LIMIT],
    }
    if icon:
        payload["icon"] = {"type": "emoji", "emoji": icon}
    page = _request("POST", "/pages", json=payload, timeout=30)
    if len(body_blocks) > APPEND_LIMIT:
        _append_blocks(page["id"], body_blocks[APPEND_LIMIT:])
    return page


def update_props(page_id: str, *, title: Optional[str] = None, status: Optional[str] = None,
                 meta: Optional[Dict[str, Any]] = None, slug: Optional[str] = None,
                 extra: Optional[Dict[str, Any]] = None) -> None:
    properties: Dict[str, Any] = extra_properties(extra) if extra else {}
    if title is not None:
        properties["Title"] = {"title": _text_item(title[:2000], {})}
    if status is not None:
        properties["Status"] = {"select": {"name": status}}
    if meta is not None:
        properties["Meta JSON"] = _rich_property(json.dumps(meta, ensure_ascii=False))
    if slug is not None:
        properties["Slug"] = _rich_property(slug)
    if properties:
        _request("PATCH", f"/pages/{page_id}", json={"properties": properties})


def replace_page_body(page_id: str, blocks: List[Dict[str, Any]]) -> None:
    """Swap a page's content in place, keeping the page (and its id, which owns the slug)."""
    for child in list_children(page_id):
        _request("DELETE", f"/blocks/{child['id']}")
    _append_blocks(page_id, blocks)


TEXT_BLOCKS = ("paragraph", "bulleted_list_item", "numbered_list_item", "quote", "callout",
               "heading_2", "heading_3", "to_do", "toggle")


def replace_text_in_page(page_id: str, find: str, replace: str) -> bool:
    """Replace the first occurrence of `find` (Markdown) in a text block, keeping formatting."""
    stack = list_children(page_id)
    while stack:
        block = stack.pop(0)
        kind = block.get("type")
        if kind in TEXT_BLOCKS:
            md = rich_to_md(block.get(kind, {}).get("rich_text", []))
            if find in md:
                new_md = md.replace(find, replace, 1)
                _request("PATCH", f"/blocks/{block['id']}", json={kind: {"rich_text": md_inline_to_rich(new_md)}})
                return True
        if block.get("has_children") and kind not in ("child_page", "child_database"):
            stack.extend(list_children(block["id"]))
    return False


def upload_file(data: bytes, filename: str, mime: str) -> str:
    """Upload a file to Notion (up to 20 MB; free Notion workspaces allow 5 MB). Returns its upload id."""
    created = _request("POST", "/file_uploads", json={"filename": filename, "content_type": mime})
    headers = {k: v for k, v in _headers().items() if k != "Content-Type"}  # requests sets the multipart one
    resp = requests.post(f"{API}/file_uploads/{created['id']}/send", headers=headers,
                         files={"file": (filename, data, mime)}, timeout=90)
    if not resp.ok:
        raise RuntimeError(f"Notion {resp.status_code}: {resp.text[:250]}")
    return created["id"]


def image_blocks(page_id: str) -> List[Dict[str, Any]]:
    """Every image in the page body: {"id", "url", "caption", "hosted"}."""
    images = []
    for block in list_children(page_id):
        if block.get("type") != "image":
            continue
        data = block["image"]
        hosted = data.get("type") in ("file", "file_upload")
        url = (data.get("file") or {}).get("url") if hosted else (data.get("external") or {}).get("url")
        images.append({"id": block["id"], "url": url or "", "hosted": hosted,
                       "caption": rich_to_md(data.get("caption", [])).strip()})
    return images


def replace_image(page_id: str, block_id: str, upload_id: str, caption: str = "") -> None:
    """Put an uploaded photo where a broken one was (same spot, same caption), then remove the old one."""
    content: Dict[str, Any] = {"type": "file_upload", "file_upload": {"id": upload_id}}
    if caption:
        content["caption"] = _text_item(caption[:1900], {})
    _request("PATCH", f"/blocks/{page_id}/children", json={"children": [_block("image", **content)], "after": block_id})
    _request("DELETE", f"/blocks/{block_id}")


def attach_file(page_id: str, upload_id: str, mime: str, caption: str = "", name: str = "") -> None:
    """Add an uploaded file to the end of a page, shown the right way for its type."""
    if mime.startswith("image/"):
        kind = "image"
    elif mime == "application/pdf":
        kind = "pdf"
    elif mime.startswith("audio/"):
        kind = "audio"
    elif mime.startswith("video/"):
        kind = "video"
    else:
        kind = "file"
    content: Dict[str, Any] = {"type": "file_upload", "file_upload": {"id": upload_id}}
    if caption:
        content["caption"] = _text_item(caption[:1900], {})
    if kind == "file" and name:
        content["name"] = name[:100]
    _append_blocks(page_id, [_block(kind, **content)])


def page_url(page_id: str) -> str:
    return f"https://www.notion.so/{page_id.replace('-', '')}"


def set_cover(page_id: str, url: str) -> None:
    _request("PATCH", f"/pages/{page_id}", json={"cover": {"type": "external", "external": {"url": url}}})


def archive_page(page_id: str) -> None:
    _request("PATCH", f"/pages/{page_id}", json={"archived": True})


def _query(filter_: Dict[str, Any], sorts: Optional[List[Dict[str, Any]]] = None, page_size: int = 10) -> List[Dict[str, Any]]:
    body: Dict[str, Any] = {"filter": filter_, "page_size": page_size}
    if sorts:
        body["sorts"] = sorts
    return _request("POST", f"/databases/{config.NOTION_DATABASE_ID}/query", json=body).get("results", [])


def find_by_slug(slug: str) -> List[Dict[str, Any]]:
    return _query(
        {"property": "Slug", "rich_text": {"equals": slug}},
        sorts=[{"timestamp": "created_time", "direction": "ascending"}],
    )


def recent_drafts(limit: int = 5) -> List[Dict[str, Any]]:
    """Posts waiting to go live: Mr. Blog's drafts and anything Amr marked Ready himself."""
    pages = _query(
        {"or": [
            {"property": "Status", "select": {"equals": "Draft"}},
            {"property": "Status", "select": {"equals": "Ready"}},
        ]},
        sorts=[{"timestamp": "last_edited_time", "direction": "descending"}],
        page_size=limit + 3,
    )
    return [p for p in pages if not page_props(p)["slug"].startswith("_")][:limit]


def recently_published(days: int = 3) -> List[Dict[str, Any]]:
    """Published posts edited in the last few days (for learning from Amr's edits)."""
    import datetime as _dt

    since = (_dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(days=days)).isoformat()
    return _query(
        {"and": [
            {"property": "Status", "select": {"equals": "Published"}},
            {"timestamp": "last_edited_time", "last_edited_time": {"on_or_after": since}},
        ]},
        sorts=[{"timestamp": "last_edited_time", "direction": "descending"}],
        page_size=6,
    )


def published_taxonomy() -> Tuple[List[str], List[str]]:
    """The tags and topics already used on published posts, so new posts reuse them."""
    tags, topics = set(), set()
    for page in _query({"property": "Status", "select": {"equals": "Published"}}, page_size=100):
        props = page_props(page)
        tags.update(t for t in props["tags"] if t)
        if props["cluster"]:
            topics.add(props["cluster"])
    return sorted(tags), sorted(topics)


def scheduled_ready(today: str, limit: int = 3) -> List[Dict[str, Any]]:
    """Ready posts whose Published Date is today or earlier (the content calendar)."""
    if "Published Date" not in schema():
        return []
    return _query(
        {"and": [
            {"property": "Status", "select": {"equals": "Ready"}},
            {"property": "Published Date", "date": {"on_or_before": today}},
        ]},
        sorts=[{"property": "Published Date", "direction": "ascending"}],
        page_size=limit,
    )


def pipeline_counts() -> Dict[str, int]:
    counts: Dict[str, int] = {}
    for status in ("Idea", "Draft", "Ready"):
        pages = _query({"property": "Status", "select": {"equals": status}}, page_size=100)
        counts[status] = len([p for p in pages if not page_props(p)["slug"].startswith("_")])
    return counts


PRIORITY_RANK = {"High": 0, "Medium": 1, "Low": 2}


def list_ideas(limit: int = 8) -> List[Dict[str, Any]]:
    pages = _query(
        {"property": "Status", "select": {"equals": "Idea"}},
        sorts=[{"timestamp": "created_time", "direction": "descending"}],
        page_size=50,
    )

    def rank(page: Dict[str, Any]) -> int:
        prio = ((page.get("properties", {}).get("Priority") or {}).get("select") or {}).get("name", "")
        return PRIORITY_RANK.get(prio, 1)

    return sorted(pages, key=rank)[:limit]


# ---------------------------------------------------------------------------
# Interview transcripts (see lib/session.py for which page is current)
# ---------------------------------------------------------------------------

def speaker_blocks(speaker_lines: List[Tuple[str, str]]) -> List[Dict[str, Any]]:
    return [
        _block("paragraph", rich_text=_text_item(f"{speaker}: ", {"bold": True}) + _text_item(text, {}))
        for speaker, text in speaker_lines
        if text
    ]


def append_markdown(page_id: str, markdown: str) -> None:
    _append_blocks(page_id, markdown_to_blocks(markdown))


def append_lines(page_id: str, speaker_lines: List[Tuple[str, str]]) -> None:
    blocks = speaker_blocks(speaker_lines)
    if blocks:
        _append_blocks(page_id, blocks)


# ---------------------------------------------------------------------------
# Bot state: processed update ids (dedupes Telegram retries) and small memory
# ---------------------------------------------------------------------------

class BotState:
    def __init__(self) -> None:
        pages = find_by_slug(STATE_SLUG)
        self.page_id: Optional[str] = pages[0]["id"] if pages else None
        self.data: Dict[str, Any] = page_props(pages[0])["meta"] if pages else {}
        self.data.setdefault("updates", [])

    def seen(self, update_id: int) -> bool:
        return update_id in self.data["updates"]

    def mark(self, update_id: int) -> None:
        self.data["updates"] = (self.data["updates"] + [update_id])[-40:]
        self.save()

    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self.data[key] = value
        self.save()

    def save(self) -> None:
        if self.page_id:
            update_props(self.page_id, meta=self.data)
        else:
            page = create_page("⚙️ Mr. Blog state (do not edit)", STATE_SLUG, "Archived", [], meta=self.data)
            self.page_id = page["id"]
