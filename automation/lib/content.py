"""Post files: slugs, frontmatter, validation and the SEO quality checklist."""

import datetime
import json
import re
import unicodedata
from typing import Any, Dict, List, Optional

from lib import config

RESERVED_SLUGS = {"rss", "feed", "page", "tag", "tags", "category", "index", "og", "drafts"}
FRONTMATTER_RE = re.compile(r"^---\r?\n([\s\S]*?)\r?\n---\r?\n?")


def slugify(value: str, fallback: str = "") -> str:
    """Lowercase ASCII words joined by hyphens. Never contains '/', '.' or '..'."""
    normalized = unicodedata.normalize("NFKD", value or "").encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", normalized.lower()).strip("-")
    slug = re.sub(r"-{2,}", "-", slug)[:80].strip("-")
    if not slug or slug in RESERVED_SLUGS:
        slug = fallback or f"post-{datetime.date.today().isoformat()}"
    return slug


def one_line(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def string_list(value: Any, limit: int = 12) -> List[str]:
    if isinstance(value, str):
        value = [v for v in value.split(",")]
    if not isinstance(value, list):
        return []
    out: List[str] = []
    for item in value:
        text = one_line(item)
        if text and text not in out:
            out.append(text)
    return out[:limit]


def parse_frontmatter(markdown_file: str) -> Dict[str, Any]:
    """Reads the simple one-line-per-key frontmatter the site uses."""
    match = FRONTMATTER_RE.match(markdown_file or "")
    data: Dict[str, Any] = {}
    if not match:
        return data
    for line in match.group(1).splitlines():
        if ":" not in line or line.strip().startswith("#"):
            continue
        key, raw = line.split(":", 1)
        raw = raw.strip()
        try:
            data[key.strip()] = json.loads(raw)
        except json.JSONDecodeError:
            data[key.strip()] = raw.strip("\"'")
    return data


def split_post(markdown_file: str) -> tuple:
    """(frontmatter dict, body markdown) of a post file."""
    match = FRONTMATTER_RE.match(markdown_file or "")
    body = markdown_file[match.end():] if match else (markdown_file or "")
    return parse_frontmatter(markdown_file), body.strip()


def build_post_file(
    title: str,
    meta: Dict[str, Any],
    body_md: str,
    *,
    notion_id: str,
    published_date: Optional[str] = None,
    cover_image: Optional[str] = None,
) -> str:
    """Builds content/blog/<slug>.md. Every value is JSON-encoded on one line, which
    the site's parser reads back exactly (quotes, colons and newlines included)."""
    today = datetime.date.today().isoformat()
    fields: List[tuple] = [
        ("title", one_line(title)),
        ("description", one_line(meta.get("description"))),
        ("date", published_date or today),
        ("updatedAt", today),
        ("author", config.AUTHOR_NAME),
        ("primaryKeyword", one_line(meta.get("primaryKeyword"))),
        ("secondaryKeywords", string_list(meta.get("secondaryKeywords"))),
        ("searchIntent", one_line(meta.get("searchIntent") or "opinion")),
        ("cluster", one_line(meta.get("cluster") or "Culture & Opinion")),
        ("contentType", one_line(meta.get("contentType") or "opinion")),
        ("schemaType", "BlogPosting"),
        ("tags", string_list(meta.get("tags"), limit=6)),
    ]
    if cover_image:
        fields.append(("coverImage", cover_image))
        fields.append(("coverAlt", one_line(meta.get("coverAlt") or title)))
    if meta.get("showDescription") is False:
        fields.append(("showDescription", False))
    fields.append(("notionId", notion_id))

    lines = ["---"]
    for key, value in fields:
        lines.append(f"{key}: {json.dumps(value, ensure_ascii=False)}")
    lines.append("published: true")
    lines.append("---")
    return "\n".join(lines) + "\n\n" + body_md.strip() + "\n"


def word_count(markdown: str) -> int:
    text = re.sub(r"```[\s\S]*?```", " ", markdown)
    text = re.sub(r"[#>*_`|\-\[\]()!]", " ", text)
    return len(text.split())


def validate_for_publish(title: str, slug: str, body_md: str) -> List[str]:
    """Hard problems that block publishing."""
    problems: List[str] = []
    if not one_line(title):
        problems.append("The post has no title.")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug or ""):
        problems.append(f"The slug '{slug}' is not a clean URL slug.")
    words = word_count(body_md)
    if words < 150:
        problems.append(f"The body is only {words} words. That looks unfinished (minimum 150).")
    if re.search(r"^#\s", body_md, flags=re.MULTILINE):
        problems.append("The body has an H1 (# heading). The title is the only H1; use ## instead.")
    if re.search(r"\[(TODO|TK|LINK|INSERT[^\]]*)\]", body_md, flags=re.IGNORECASE):
        problems.append("The body still contains a placeholder like [TODO] or [LINK].")
    return problems


def review_text(body_md: str) -> str:
    """The post as a reviewer should read it: photos become a short [photo: caption] note instead of
    a long Notion file link, so the whole post fits and nothing at the end gets cut off."""
    body_md = re.sub(r"!\[([^\]]*)\]\((?:[^()\s]|\([^()\s]*\))+(?:\s+\"[^\"]*\")?\)",
                     lambda m: f"[photo: {m.group(1).strip() or 'no caption'}]", body_md)
    return body_md


def keyword_form(text: str) -> str:
    """Text as Google reads it for a keyword match: "Sylvester Stallone’s Career" counts as
    "sylvester stallone career" (any apostrophe, possessive 's, case, punctuation, extra spaces)."""
    text = (text or "").lower().replace("’", "'").replace("‘", "'")
    text = re.sub(r"'s\b|s'(?=\s|$)", lambda m: "" if m.group(0) == "'s" else "s", text)
    text = re.sub(r"[^\w\s]", " ", text)
    return " " + re.sub(r"\s+", " ", text).strip() + " "


def has_keyword(keyword: str, text: str) -> bool:
    kw = keyword_form(keyword).strip()
    return bool(kw) and f" {kw} " in keyword_form(text)


def seo_report(title: str, meta: Dict[str, Any], body_md: str) -> List[Dict[str, Any]]:
    """Soft quality checks. Each item: {"ok": bool, "label": str}."""
    keyword = one_line(meta.get("primaryKeyword")).lower()
    description = one_line(meta.get("description"))
    first_para = next((p for p in re.split(r"\n\s*\n", body_md.strip()) if p and not p.startswith("#")), "").lower()
    headings = re.findall(r"^#{2,3}\s+(.+)$", body_md, flags=re.MULTILINE)
    words = word_count(body_md)
    internal_links = re.findall(r"\]\((/[^)]*|https?://(?:www\.)?amrz9\.com[^)]*)\)", body_md)
    quotes = re.findall(r"^>\s", body_md, flags=re.MULTILINE)

    checks = [
        (20 <= len(title) <= 65, f"Title length {len(title)} chars (aim 20–65)"),
        (120 <= len(description) <= 160, f"Meta description {len(description)} chars (aim 120–160)"),
        (bool(keyword), "Primary keyword chosen"),
        (has_keyword(keyword, title), "Keyword appears in the title"),
        (has_keyword(keyword, first_para), "Keyword appears in the opening paragraph"),
        (any(has_keyword(keyword, h) for h in headings), "Keyword appears in a subheading"),
        (len(headings) >= 3, f"{len(headings)} subheadings (aim 3+)"),
        (words >= 700, f"{words} words (aim 700+ for search)"),
        (len(internal_links) >= 1, f"{len(internal_links)} internal link(s) to amrz9.com"),
        (len(quotes) >= 1, "Has a quotable blockquote"),
        (bool(keyword) and keyword_form(body_md).count(keyword_form(keyword).strip()) <= max(3, words // 120),
         "Keyword not stuffed"),
    ]
    return [{"ok": ok, "label": label} for ok, label in checks]
