"""Mr. Blog's brain: interview turns, the research → write → edit pipeline,
revisions, and publishing a Notion draft to the site."""

import hashlib
import hmac
import json
import re
from typing import Any, Dict, List, Optional, Tuple

import requests

from lib import config, content, gemini, github, guide, llm, notion, prompts, seo_tools
from lib.tg import Deadline


# ---------------------------------------------------------------------------
# Interview
# ---------------------------------------------------------------------------

def count_exchanges(transcript: str) -> int:
    return len(re.findall(r"^\*\*Amr:\*\*", transcript, flags=re.MULTILINE))


def interview_turn(
    transcript: str, text: str, deadline: Deadline, audio: Optional[Tuple[bytes, str]] = None,
    attachment: Optional[Tuple[bytes, str]] = None,
) -> Tuple[str, str]:
    """Returns (what Amr said, Mr. Blog's reply). With no text and no audio, Mr. Blog opens,
    resumes, or answers the last unanswered message already in the transcript."""
    posts = github.existing_posts(limit=25)
    exchanges = count_exchanges(transcript)
    if audio:
        data = gemini.generate_json(
            prompts.INTERVIEWER_SYSTEM,
            prompts.voice_interview_prompt(transcript, posts, exchanges),
            deadline,
            media=audio,
            max_seconds=60,
        )
        return str(data.get("userSaid") or "[voice note]"), str(data.get("reply") or "")
    if attachment:
        # Only Gemini can look at images and PDFs here.
        latest = (text or "What do you think of this?") + "\n(He attached the file above: look at it closely.)"
        result = gemini.generate(
            prompts.INTERVIEWER_SYSTEM,
            prompts.interview_prompt(transcript, latest, posts, exchanges),
            deadline,
            media=attachment,
            temperature=0.9,
            max_seconds=60,
        )
        return text, result["text"]
    result = llm.generate(
        prompts.INTERVIEWER_SYSTEM,
        prompts.interview_prompt(transcript, text, posts, exchanges),
        deadline,
        tier="chat",
        temperature=0.9,
        max_seconds=50,
    )
    return text, result["text"]


# ---------------------------------------------------------------------------
# Drafting pipeline: research → write → automated checks → editor pass
# ---------------------------------------------------------------------------

def _clean_draft(draft: Dict[str, Any]) -> Dict[str, Any]:
    title = content.one_line(draft.get("title")) or "Untitled draft"
    draft["title"] = title
    draft["slug"] = content.slugify(draft.get("slug") or "", fallback=content.slugify(title))
    draft["description"] = content.one_line(draft.get("description"))
    draft["primaryKeyword"] = content.one_line(draft.get("primaryKeyword"))
    draft["secondaryKeywords"] = content.string_list(draft.get("secondaryKeywords"), limit=6)
    draft["tags"] = content.string_list(draft.get("tags"), limit=6)
    draft["imageQueries"] = content.string_list(draft.get("imageQueries"), limit=3)
    draft["titleOptions"] = [
        t for t in content.string_list(draft.get("titleOptions"), limit=3) if t.lower() != title.lower()
    ][:2]
    body = str(draft.get("bodyMarkdown") or "").strip()
    # The page title is the H1; demote any H1 the model added.
    draft["bodyMarkdown"] = re.sub(r"^#\s+", "## ", body, flags=re.MULTILINE)
    return draft


def _failed_checks(draft: Dict[str, Any], guide_md: str = "") -> List[str]:
    report = content.seo_report(draft["title"], draft, draft["bodyMarkdown"])
    failed = [item["label"] for item in report if not item["ok"]]
    for phrase in guide.banned_hits(draft["bodyMarkdown"], guide_md):
        failed.append(f'Uses a banned phrase: "{phrase}" (rewrite that sentence)')
    if re.search(r"^##\s+Key takeaways", draft["bodyMarkdown"], flags=re.MULTILINE | re.IGNORECASE):
        failed.append("Has a Key takeaways box: replace it with a real payoff paragraph")
    return failed


# ---------------------------------------------------------------------------
# The brief: everything gathered, distilled to one screen before any writing
# ---------------------------------------------------------------------------

BRIEF_HEADING = "## Brief"
RESEARCH_HEADING = "## Research notes"


def last_section(md: str, heading: str) -> str:
    """Text under the LAST occurrence of a ## heading (the brief can be redone)."""
    parts = re.split(rf"^{re.escape(heading)}\s*$", md, flags=re.MULTILINE)
    if len(parts) < 2:
        return ""
    return re.split(r"^## ", parts[-1], maxsplit=1, flags=re.MULTILINE)[0].strip()


def research_topic(material: str, deadline: Deadline) -> Tuple[str, List[Dict[str, str]]]:
    if not config.RESEARCH_ENABLED or deadline.remaining() < 120:
        return "", []
    try:
        result = gemini.generate(
            prompts.RESEARCH_SYSTEM, prompts.research_prompt(material), deadline, search=True, max_seconds=45,
        )
        return result["text"], result["sources"]
    except gemini.GeminiError as exc:
        print(f"[research] skipped: {exc}")
        return "", []


def make_brief(material: str, deadline: Deadline, research: Optional[str] = None) -> Dict[str, Any]:
    """Returns {"brief": dict, "research": str}. Research runs only when not given."""
    if research is None:
        research, _ = research_topic(material, deadline)
    guide_md, _ = guide.load()
    brief = llm.generate_json(
        prompts.BRIEF_SYSTEM, prompts.brief_prompt(material, research, guide_md), deadline,
        tier="pro", max_seconds=90, temperature=0.5,
    )
    return {"brief": brief, "research": research}


def brief_markdown(brief: Dict[str, Any]) -> str:
    def items(key: str) -> str:
        return "\n".join(f"- {content.one_line(x)}" for x in content.string_list(brief.get(key), limit=6))

    lines = [f"**The take:** {content.one_line(brief.get('take'))}"]
    for key, label in (("whyNow", "Why now"), ("personalThread", "Your personal thread"),
                       ("newcomers", "For newcomers"), ("freshAngle", "Fresh angle"),
                       ("otherSide", "The other side"), ("payoff", "The payoff")):
        if content.one_line(brief.get(key)):
            lines.append(f"**{label}:** {content.one_line(brief.get(key))}")
    if items("bestMaterial"):
        lines += ["**Best material:**", items("bestMaterial")]
    if items("alreadySaid"):
        lines += ["**Already said everywhere (keep short):**", items("alreadySaid")]
    if items("titles"):
        lines += ["**Title ideas:**", items("titles")]
    if content.one_line(brief.get("missing")):
        lines.append(f"**⚠️ Weak spot:** {content.one_line(brief.get('missing'))}")
    return "\n".join(lines)


def seo_score(draft: Dict[str, Any]) -> float:
    report = content.seo_report(draft["title"], draft, draft["bodyMarkdown"])
    return round(sum(1 for item in report if item["ok"]) / len(report), 2) if report else 0.0


def research_keywords(transcript: str, deadline: Deadline) -> List[str]:
    """Real search queries around the topic, from Google Autocomplete (free, no key)."""
    try:
        seeds = llm.generate_json(
            prompts.KEYWORD_SEEDS_SYSTEM, prompts.keyword_seeds_prompt(transcript), deadline, max_seconds=25
        ).get("seeds")
    except llm.LLMError as exc:
        print(f"[keywords] skipped: {exc}")
        return []
    return seo_tools.keyword_ideas(content.string_list(seeds, limit=3), deadline)


def run_draft_pipeline(transcript: str, deadline: Deadline, progress) -> Dict[str, Any]:
    """Writes from the topic page. Uses the brief and research saved on it when there is one."""
    posts = github.existing_posts()
    guide_md, _ = guide.load()
    brief_md = last_section(transcript, BRIEF_HEADING)
    saved_research = last_section(transcript, RESEARCH_HEADING)

    keywords: List[str] = []
    if deadline.remaining() > 220:
        progress("🔑 Finding what people actually search for...")
        keywords = research_keywords(transcript, deadline)

    research, sources = saved_research, []
    if not research and config.RESEARCH_ENABLED and deadline.remaining() > 200:
        progress("🔎 Researching facts to back up your points...")
        try:
            result = gemini.generate(
                prompts.RESEARCH_SYSTEM, prompts.research_prompt(transcript), deadline,
                search=True, max_seconds=45,
            )
            research, sources = result["text"], result["sources"]
        except gemini.GeminiError as exc:
            print(f"[research] skipped: {exc}")

    progress("✍️ Writing the draft in your voice...")
    draft = _clean_draft(llm.generate_json(
        prompts.WRITER_SYSTEM,
        prompts.writer_prompt(transcript, research, posts, keywords, guide=guide_md, brief=brief_md), deadline,
        tier="pro", max_seconds=120, temperature=0.8,
    ))

    editor_notes: List[str] = []
    if deadline.remaining() > 75:
        progress("🧐 Editor pass: checking voice, facts and SEO...")
        try:
            edited = llm.generate_json(
                prompts.EDITOR_SYSTEM,
                prompts.editor_prompt(draft, transcript, _failed_checks(draft, guide_md), posts, guide=guide_md),
                deadline, tier="pro", max_seconds=100, temperature=0.4,
            )
            editor_notes = content.string_list(edited.pop("editorNotes", []), limit=6)
            # Keep fields the editor dropped.
            draft = _clean_draft({**draft, **{k: v for k, v in edited.items() if v}})
        except llm.LLMError as exc:
            editor_notes = [f"Editor pass skipped: {exc}"]

    draft["research"] = research
    draft["sources"] = sources[:8]
    draft["editorNotes"] = editor_notes
    draft["searchQueries"] = keywords
    return draft


def draft_meta(draft: Dict[str, Any]) -> Dict[str, Any]:
    keys = (
        "description", "primaryKeyword", "secondaryKeywords", "searchIntent", "cluster",
        "contentType", "tags", "socialPost", "titleOptions", "imageQueries",
    )
    meta = {k: draft.get(k) for k in keys if draft.get(k) not in (None, "", [])}
    if draft.get("sources"):
        meta["sources"] = [{"title": s.get("title", ""), "uri": s.get("uri", "")} for s in draft["sources"]]
    return meta


CONTENT_TYPES = {"opinion", "guide", "case-study", "explainer"}


def draft_columns(draft: Dict[str, Any], body: str) -> Dict[str, Any]:
    """Values for the Notion columns you can see and filter on."""
    content_type = str(draft.get("contentType") or "").strip().lower()
    return {
        "Description": draft.get("description", ""),
        "Tags": draft.get("tags") or [],
        "Content Type": content_type if content_type in CONTENT_TYPES else "",
        "Words": content.word_count(body),
        "SEO Score": seo_score({**draft, "bodyMarkdown": body}),
    }


def save_draft_to_notion(draft: Dict[str, Any], idea_id: Optional[str] = None,
                         interview_id: Optional[str] = None) -> Dict[str, Any]:
    blocks = notion.markdown_to_blocks(draft["bodyMarkdown"])
    meta = draft_meta(draft)
    meta["seoFor"] = text_fingerprint(draft["bodyMarkdown"])
    if interview_id:  # lets 🔄 Rewrite start again from the conversation
        meta["interviewId"] = interview_id
    original = save_original(draft["title"], draft["bodyMarkdown"])
    if original:
        meta["originalId"] = original
    page = notion.create_page(
        draft["title"], draft["slug"], "Draft", blocks,
        primary_keyword=draft.get("primaryKeyword", ""),
        cluster=draft.get("cluster", ""),
        meta=meta,
        icon="📝",
        extra=draft_columns(draft, draft["bodyMarkdown"]),
    )
    if idea_id:
        try:  # the idea became this draft; take it off the ideas list
            notion.update_props(idea_id, status="Archived")
        except RuntimeError as exc:
            print(f"[idea] could not archive {idea_id}: {exc}")
    return page


# ---------------------------------------------------------------------------
# Revisions (works on the live Notion page, so Amr's manual edits are kept)
# ---------------------------------------------------------------------------

ORIGINAL_SLUG = "_original_draft"


def save_original(title: str, body: str) -> Optional[str]:
    """Keep Mr. Blog's own version, so he can learn from what Amr changes before publishing."""
    try:
        page = notion.create_page(f"🤖 Mr. Blog's version: {title}"[:180], ORIGINAL_SLUG, "Archived",
                                  notion.markdown_to_blocks(body), icon="🤖")
        return page["id"]
    except RuntimeError as exc:
        print(f"[original] not saved: {exc}")
        return None


def learn_from_published(deadline: Deadline, limit: int = 2) -> List[Dict[str, Any]]:
    """Compare Mr. Blog's drafts with what Amr published and add lasting lessons to the guide."""
    import difflib

    lessons: List[Dict[str, Any]] = []
    for page in notion.recently_published(days=3)[:6]:
        if len(lessons) >= limit or deadline.remaining() < 60:
            break
        props = notion.page_props(page)
        meta = props["meta"]
        if meta.get("learned") or not meta.get("originalId"):
            continue
        try:
            original = notion.read_page_markdown(meta["originalId"])
            final = notion.read_page_markdown(page["id"])
        except RuntimeError as exc:
            print(f"[learn] skipped {props['title']}: {exc}")
            continue
        changed = 1 - difflib.SequenceMatcher(None, original.split(), final.split()).ratio()
        result: Dict[str, Any] = {"voice": [], "banned": []}
        if changed > 0.03 or meta.get("revisionRequests"):
            try:
                result = llm.generate_json(
                    prompts.LEARN_SYSTEM, prompts.learn_prompt(original, final, meta.get("revisionRequests") or []),
                    deadline, tier="pro", max_seconds=60, temperature=0.3,
                )
            except llm.LLMError as exc:
                print(f"[learn] {exc}")
                continue
        voice = content.string_list(result.get("voice"), limit=3)
        banned = content.string_list(result.get("banned"), limit=3)
        if voice or banned:
            guide.add_learnings(voice, banned)
            lessons.append({"title": props["title"], "voice": voice, "banned": banned})
        notion.update_props(page["id"], meta={**meta, "learned": True})
    return lessons


def rewrite_draft(page_id: str, deadline: Deadline, progress) -> Dict[str, Any]:
    """Write the post again from scratch. From the original interview when we have it (full
    keyword research, research and editor pass), otherwise from the current draft."""
    props = notion.page_props(notion.get_page(page_id))
    interview_id = props["meta"].get("interviewId")
    transcript = ""
    if interview_id:
        try:
            transcript = notion.read_page_markdown(interview_id)
        except RuntimeError as exc:
            print(f"[rewrite] interview {interview_id} unreadable: {exc}")
    if not transcript.strip():
        progress("✍️ Rewriting from the current draft...")
        result = revise_draft(page_id, prompts.FULL_REWRITE_REQUEST, deadline)
        return {"mode": "revise", **result}
    draft = run_draft_pipeline(transcript, deadline, progress)
    page = save_draft_to_notion(draft, interview_id=interview_id)
    notion.archive_page(page_id)
    return {"mode": "pipeline", "draft": draft, "page": page}


def revise_draft(page_id: str, request: str, deadline: Deadline) -> Dict[str, Any]:
    props = notion.page_props(notion.get_page(page_id))
    body = notion.read_page_markdown(page_id)
    meta = props["meta"]
    meta["description"] = props["description"] or meta.get("description", "")
    result = llm.generate_json(
        prompts.REVISER_SYSTEM,
        prompts.revise_prompt(props["title"], meta.get("description", ""), body, request),
        deadline, tier="pro", max_seconds=120, temperature=0.5,
    )
    new_body = re.sub(r"^#\s+", "## ", str(result.get("bodyMarkdown") or body).strip(), flags=re.MULTILINE)
    if request not in (prompts.LONGER_REQUEST, prompts.FULL_REWRITE_REQUEST):
        meta["revisionRequests"] = (list(meta.get("revisionRequests") or []) + [request[:300]])[-8:]
    new_title = content.one_line(result.get("title")) or props["title"]
    meta["description"] = content.one_line(result.get("description")) or meta.get("description", "")

    # A fresh page per version: fast, and the previous version stays in Notion's trash.
    columns = draft_columns(
        {**meta, "title": new_title, "tags": props["tags"] or meta.get("tags"),
         "contentType": props["contentType"] or meta.get("contentType"),
         "primaryKeyword": props["primaryKeyword"]},
        new_body,
    )
    original = save_original(new_title, new_body)
    if original:
        meta["originalId"] = original
    page = notion.create_page(
        new_title, props["slug"], "Draft", notion.markdown_to_blocks(new_body),
        primary_keyword=props["primaryKeyword"], cluster=props["cluster"] or meta.get("cluster", ""),
        meta=meta, icon="📝", extra=columns,
    )
    notion.archive_page(page_id)
    return {
        "page": page,
        "title": new_title,
        "meta": meta,
        "body": new_body,
        "summary": content.one_line(result.get("changeSummary")),
    }


# ---------------------------------------------------------------------------
# Publishing
# ---------------------------------------------------------------------------

IMAGE_EXT = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/gif": "gif", "image/svg+xml": "svg"}
MAX_IMAGE_BYTES = 8 * 1024 * 1024


def _download_image(url: str) -> Optional[Tuple[bytes, str]]:
    try:
        resp = requests.get(url, timeout=20)
    except requests.RequestException:
        return None
    mime = resp.headers.get("Content-Type", "").split(";")[0].strip().lower()
    if not resp.ok or mime not in IMAGE_EXT or len(resp.content) > MAX_IMAGE_BYTES:
        return None
    return resp.content, IMAGE_EXT[mime]


# Photos show in 16:9 frames on the site: the lead 760x428, the rest 600x338. Files are kept at twice
# that (sharp on phones and retina screens) and never bigger: 1520x855 fits every frame.
PHOTO_BOX = (1520, 855)


def optimize_image(data: bytes, ext: str) -> Tuple[bytes, str]:
    """Shrinks a photo to the site's frame size (fits 1520x855, never cropped or enlarged), saved as
    WebP. Looks the same, usually 5-10x lighter. GIFs (animation), SVGs and anything that fails stay as is."""
    if ext in ("gif", "svg"):
        return data, ext
    try:
        from io import BytesIO
        from PIL import Image, ImageOps

        img = Image.open(BytesIO(data))
        img = ImageOps.exif_transpose(img)
        if img.mode in ("P", "LA", "PA"):
            img = img.convert("RGBA")
        elif img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGB")
        resized = img.size[0] > PHOTO_BOX[0] or img.size[1] > PHOTO_BOX[1]
        if resized:
            img.thumbnail(PHOTO_BOX, Image.LANCZOS)
        out = BytesIO()
        img.save(out, "WEBP", quality=80, method=6)
        small = out.getvalue()
    except Exception as exc:
        print(f"[images] kept original: {exc}")
        return data, ext
    if len(small) >= len(data) and not resized:
        return data, ext
    return small, "webp"


def missing_descriptions(page_id: str) -> List[Dict[str, Any]]:
    """Photos with no caption and no description from Amr: Google can't see them, so he's asked."""
    meta = notion.page_props(notion.get_page(page_id))["meta"]
    known = set((meta.get("imageAlts") or {}).keys()) | set(meta.get("altSkipped") or [])
    return [img for img in notion.image_blocks(page_id) if not img["caption"] and img["id"] not in known]


def save_description(page_id: str, block_id: str, text: str) -> None:
    props = notion.page_props(notion.get_page(page_id))
    meta = dict(props["meta"])
    alts = dict(meta.get("imageAlts") or {})
    alts[block_id] = content.one_line(text)[:200]
    meta["imageAlts"] = alts
    notion.update_props(page_id, meta=meta)


def skip_descriptions(page_id: str, block_ids: List[str]) -> None:
    props = notion.page_props(notion.get_page(page_id))
    meta = dict(props["meta"])
    meta["altSkipped"] = sorted(set(meta.get("altSkipped") or []) | set(block_ids))
    notion.update_props(page_id, meta=meta)


def _resolve_slug(wanted: str, notion_id: str, adopt: str = "") -> Tuple[str, Optional[Dict[str, Any]]]:
    """Find a slug that is free or already belongs to this Notion page.
    Returns (slug, existing file info for this page or None)."""
    candidate = wanted
    for n in range(2, 12):
        existing = github.get_file(f"content/blog/{candidate}.md")
        if not existing:
            return candidate, None
        owner = content.parse_frontmatter(existing["text"]).get("notionId")
        # A hand-written post (no notionId) can be taken over by the Notion page made from it by /refresh.
        if owner == notion_id or (not owner and adopt and adopt == candidate):
            return candidate, existing
        candidate = f"{wanted}-{n}"
    raise RuntimeError(f"Could not find a free slug for '{wanted}'.")


def _page_meta(props: Dict[str, Any]) -> Dict[str, Any]:
    meta = props["meta"]
    # Edits made in Notion's columns win over what the bot generated.
    if props["primaryKeyword"]:
        meta["primaryKeyword"] = props["primaryKeyword"]
    if props["description"]:
        meta["description"] = content.one_line(props["description"])
    if props["tags"]:
        meta["tags"] = props["tags"]
    if props["cluster"]:
        meta["cluster"] = props["cluster"]
    if props["contentType"]:
        meta["contentType"] = props["contentType"]
    return meta


def text_fingerprint(body: str) -> str:
    """Identifies the wording of a post, ignoring photo links (Notion changes those on every read)."""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", body)
    text = re.sub(r"\s+", " ", text).strip().lower()
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]


def needs_seo(page_id: str) -> bool:
    """True when the text changed since the SEO was last chosen (Amr wrote or edited it himself)."""
    props = notion.page_props(notion.get_page(page_id))
    body = notion.read_page_markdown(page_id, lambda url, caption, hosted: url)
    return props["meta"].get("seoFor") != text_fingerprint(body)


def _keyword_tips(title: str, meta: Dict[str, Any], body: str) -> List[str]:
    """Plain checks of the text against the locked keyword: where an edit dropped it."""
    keyword = content.one_line(meta.get("primaryKeyword")).lower()
    if not keyword:
        return []
    labels = {c["label"]: c["ok"] for c in content.seo_report(title, meta, body)}
    tips = []
    if labels.get("Keyword appears in the opening paragraph") is False:
        tips.append(f"\"{keyword}\" isn't in your first paragraph anymore. Working it back in helps Google.")
    if labels.get("Keyword appears in a subheading") is False:
        tips.append(f"No subheading mentions \"{keyword}\". One that does helps.")
    if labels.get("Keyword appears in the title") is False:
        tips.append(f"The title doesn't include \"{keyword}\".")
    if labels.get("Keyword not stuffed") is False:
        tips.append(f"\"{keyword}\" appears a lot now. Fewer mentions read better and rank better.")
    return tips[:3]


def optimize_seo(page_id: str, deadline: Deadline, force: bool = False) -> Dict[str, Any]:
    """Picks the keyword, description, tags and topic for the post AS WRITTEN, right before publishing.
    The text itself is never touched. Anything Amr typed into the Notion columns himself is kept.
    Once a post is live its SEO is locked: later edits are only checked against the same keyword
    (changing a live page's keyword resets what Google learned), unless Amr asks (force)."""
    page = notion.get_page(page_id)
    props = notion.page_props(page)
    title = content.one_line(props["title"])
    meta = dict(props["meta"])
    body = notion.read_page_markdown(page_id, lambda url, caption, hosted: url)

    if meta.get("seoChosen") and not force:
        current = _page_meta(props)
        meta["seoFor"] = text_fingerprint(body)
        score = seo_score({**current, "title": title, "bodyMarkdown": body})
        notion.update_props(page_id, meta=meta, extra={"SEO Score": score})
        return {"locked": True, "keyword": current.get("primaryKeyword", ""),
                "description": current.get("description", ""), "tags": current.get("tags") or [],
                "score": score, "tips": _keyword_tips(title, current, body)}

    # A column that differs from what the bot last saved was typed by Amr: he wins.
    mine = {
        "description": bool(props["description"]) and content.one_line(props["description"]) != content.one_line(meta.get("description")),
        "primaryKeyword": bool(props["primaryKeyword"]) and props["primaryKeyword"] != meta.get("primaryKeyword"),
        "tags": bool(props["tags"]) and list(props["tags"]) != list(meta.get("tags") or []),
        "cluster": bool(props["cluster"]) and props["cluster"] != meta.get("cluster"),
    }

    queries = research_keywords(f"TITLE: {title}\n\n{body[:5000]}", deadline) if deadline.remaining() > 200 else []
    known_tags, known_topics = notion.published_taxonomy()
    failed = [c["label"] for c in content.seo_report(title, _page_meta(props), body) if not c["ok"]]
    result = llm.generate_json(
        prompts.SEO_TUNE_SYSTEM, prompts.seo_tune_prompt(title, content.review_text(body), queries, known_tags, known_topics, failed),
        deadline, max_seconds=45, temperature=0.3,
    )

    keyword = content.one_line(result.get("primaryKeyword")).lower()
    description = content.one_line(result.get("description"))
    content_type = str(result.get("contentType") or "").strip().lower()
    new = {
        "primaryKeyword": props["primaryKeyword"] if mine["primaryKeyword"] else keyword,
        "secondaryKeywords": content.string_list(result.get("secondaryKeywords"), limit=5),
        "description": content.one_line(props["description"]) if mine["description"] else description,
        "tags": list(props["tags"]) if mine["tags"] else _clean_tags(result.get("tags"), 6),
        "cluster": props["cluster"] if mine["cluster"] else content.one_line(result.get("cluster")),
        "contentType": content_type if content_type in CONTENT_TYPES else meta.get("contentType", ""),
        "searchIntent": content.one_line(result.get("searchIntent")),
        "socialPost": str(result.get("socialPost") or "").strip(),
    }
    meta.update({k: v for k, v in new.items() if v})
    options = [t for t in content.string_list(result.get("titleOptions"), limit=2) if t.strip() and t != title]
    if options:
        meta["titleOptions"] = options
    queries_for_photos = content.string_list(result.get("imageQueries"), limit=3)
    if queries_for_photos:
        meta["imageQueries"] = queries_for_photos
    meta["seoFor"] = text_fingerprint(body)
    meta["seoChosen"] = True  # picked for Amr's own text: locks once the post is live
    meta["searchQueries"] = queries[:10]
    score = seo_score({**meta, "title": title, "bodyMarkdown": body})
    notion.update_props(page_id, meta=meta, extra={
        "Description": meta.get("description", ""),
        "Primary Keyword": meta.get("primaryKeyword", ""),
        "Tags": meta.get("tags") or [],
        "Cluster": meta.get("cluster", ""),
        "Content Type": meta.get("contentType", ""),
        "SEO Score": score,
    })
    return {"locked": False, "keyword": meta.get("primaryKeyword", ""), "description": meta.get("description", ""),
            "tags": meta.get("tags") or [], "score": score,
            "tips": content.string_list(result.get("tips"), limit=3)}


def needs_prepare(page_id: str) -> bool:
    """True for a post whose current text Mr. Blog hasn't gone over yet: one Amr wrote elsewhere and
    pasted in, or edited after the last check. His own unchanged drafts don't need it."""
    props = notion.page_props(notion.get_page(page_id))
    meta = props["meta"]
    body = notion.read_page_markdown(page_id, lambda url, caption, hosted: url)
    fingerprint = text_fingerprint(body)
    return fingerprint not in (meta.get("seoFor"), meta.get("preparedFor"))


def fact_check(title: str, body: str, deadline: Deadline) -> List[str]:
    if not config.RESEARCH_ENABLED or deadline.remaining() < 90:
        return []
    try:
        text = gemini.generate(prompts.FACTCHECK_SYSTEM, prompts.factcheck_prompt(title, content.review_text(body)), deadline,
                               search=True, max_seconds=50)["text"].strip()
    except gemini.GeminiError as exc:
        print(f"[factcheck] skipped: {exc}")
        return []
    if text.upper().startswith("OK"):
        return []
    return [ln.lstrip("-• ").strip() for ln in text.splitlines() if ln.strip().startswith(("-", "•"))][:4]


def suggest_links_out(title: str, body: str, slug: str, deadline: Deadline) -> List[Dict[str, str]]:
    """Up to 2 light edits that link this post to older ones, on words already there. Not applied yet."""
    if deadline.remaining() < 60:
        return []
    posts = [p for p in github.existing_posts(limit=30) if not p["url"].rstrip("/").endswith(f"/{slug}")]
    if not posts:
        return []
    try:
        raw = llm.generate_json(prompts.LINK_OUT_SYSTEM, prompts.link_out_prompt(title, content.review_text(body), posts),
                                deadline, max_seconds=35).get("links")
    except llm.LLMError as exc:
        print(f"[links] skipped: {exc}")
        return []
    allowed = {p["url"].rstrip("/") for p in posts}
    out: List[Dict[str, str]] = []
    for item in raw if isinstance(raw, list) else []:
        find, replace = str(item.get("find") or ""), str(item.get("replace") or "")
        target = re.search(r"\]\((/blog/[^)\s]+)\)", replace)
        if not find or body.count(find) != 1 or not target or target.group(1).rstrip("/") not in allowed:
            continue
        if _strip_links(replace) != find or find.lstrip().startswith(("#", "-", ">")) or "](" in find:
            continue  # links only: the words themselves must stay exactly as Amr wrote them
        out.append({"find": find, "replace": replace, "title": content.one_line(item.get("title"))})
    return out[:2]


def _issue(where: str, problem: str, fix: str) -> Dict[str, str]:
    return {"where": content.one_line(where)[:200], "problem": content.one_line(problem), "fix": content.one_line(fix)}


MAX_PHOTOS = 5  # the lead photo plus 4; every photo shows in the same 16:9 frame on the site


def system_checks(title: str, meta: Dict[str, Any], body: str) -> Tuple[List[Dict[str, str]], List[Dict[str, str]]]:
    """The rules that can be checked exactly, written as fixes that point at the text. (must, could)"""
    must: List[Dict[str, str]] = []
    could: List[Dict[str, str]] = []
    keyword = content.one_line(meta.get("primaryKeyword")).lower()
    slug = content.slugify(title) or "post"
    for problem in content.validate_for_publish(title, slug, body):
        must.append(_issue("Whole post", problem, "Fix this before publishing."))
    ok = {c["label"]: c["ok"] for c in content.seo_report(title, meta, body)}
    first_para = next((p for p in re.split(r"\n\s*\n", body.strip()) if p and not p.startswith(("#", "!["))), "")
    headings = re.findall(r"^#{2,3}\s+(.+)$", body, flags=re.MULTILINE)
    photos = re.findall(r"^!\[([^\]]*)\]", body, flags=re.MULTILINE)
    if len(photos) > MAX_PHOTOS:
        must.append(_issue("Photos", f"The post has {len(photos)} photos; the standard is at most {MAX_PHOTOS} "
                                     "(the lead photo plus 4).",
                           f"Remove {len(photos) - MAX_PHOTOS} photo(s) in Notion: keep the ones that show "
                           "something the words can't."))
    if not 20 <= len(title) <= 65:
        must.append(_issue(f"Title: {title}", f"The title is {len(title)} characters; Google cuts titles after about 65.",
                           "Make it 20-65 characters and keep the claim."))
    if keyword and ok.get("Keyword appears in the opening paragraph") is False:
        must.append(_issue(f"Opening paragraph: {first_para[:160]}",
                           f"The keyword \"{keyword}\" isn't in the first paragraph, which is what Google and AI answers read first.",
                           f"Work \"{keyword}\" (or a very close form) into the first paragraph naturally, without changing its point."))
    if keyword and ok.get("Keyword appears in a subheading") is False:
        must.append(_issue("Subheadings: " + " | ".join(headings[:6]),
                           f"No subheading mentions \"{keyword}\".",
                           f"Rename ONE subheading so it includes \"{keyword}\" and still describes its section."))
    if len(headings) < 3:
        must.append(_issue("Structure", f"The post has {len(headings)} subheading(s).",
                           "Split it into at least 3 sections with descriptive ## subheadings."))
    if keyword and ok.get("Keyword not stuffed") is False:
        must.append(_issue("Whole post", f"\"{keyword}\" is repeated too often; it reads as stuffing.",
                           f"Keep \"{keyword}\" to a few natural mentions; use plain wording elsewhere."))
    if keyword and ok.get("Keyword appears in the title") is False:
        could.append(_issue(f"Title: {title}", f"The title doesn't include \"{keyword}\".",
                            f"If it still sounds like you, work \"{keyword}\" into the title."))
    if ok.get("Has a quotable blockquote") is False:
        could.append(_issue("Whole post", "There's no standout quotable line.",
                            "Turn your sharpest one-line point into a quote block (> ...)."))
    if content.word_count(body) < 700:
        could.append(_issue("Whole post", f"{content.word_count(body)} words; posts under 700 rarely rank.",
                            "Only if you have more to say: deepen one section with an example."))
    return must, could


def fix_list_text(title: str, keyword: str, must: List[Dict[str, str]], could: List[Dict[str, str]]) -> str:
    """The review as one message Amr can paste into ChatGPT or Claude as-is."""
    lines = [f"Revise my blog post \"{title}\". Fix ONLY the points below and keep everything else exactly "
             "as it is: same words, same structure, same voice, same opinions. Return the full post.",
             ""]
    if keyword:
        lines += [f"Main search keyword (use it naturally, never stuff it): {keyword}", ""]
    lines.append("Must fix:")
    for i, item in enumerate(must, 1):
        lines.append(f"{i}. Where: \"{item['where']}\"\n   Problem: {item['problem']}\n   Fix: {item['fix']}")
    if could:
        lines += ["", "Optional (only if it keeps my voice):"]
        lines += [f"- Where: \"{c['where']}\" Problem: {c['problem']} Fix: {c['fix']}" for c in could]
    return "\n".join(lines)


def review_draft(page_id: str, deadline: Deadline, progress=lambda _msg: None) -> Dict[str, Any]:
    """Mr. Blog's review of a post Amr wrote himself, against the system: it tidies the page, does
    the SEO, fact-checks, suggests links, and lists every place the TEXT breaks the system, pointing
    at the actual sentences. The post can only go live once nothing is left to fix (or Amr overrides)."""
    result = prepare_draft(page_id, deadline, progress)
    props = notion.page_props(notion.get_page(page_id))
    meta = dict(props["meta"])
    body = notion.read_page_markdown(page_id, lambda url, caption, hosted: url)
    title = result["title"]
    current = _page_meta(props)
    keyword = content.one_line(current.get("primaryKeyword")).lower()

    must, could = system_checks(title, current, body)
    # Fact flags never block: an AI can be out of date about recent events (it once insisted a
    # show had 2 seasons when it had 4). They're listed for Amr to double-check.
    could += [_issue(f.split(":", 1)[0], "Double-check this claim (search says it may be wrong or outdated).", f)
              for f in result["facts"]]
    previous = [f"{i.get('where')}: {i.get('fix')}" for i in (meta.get("review") or {}).get("must", [])]
    progress("🧐 Reviewing your text against the writing guide...")
    try:
        guide_md, _ = guide.load()
        found = [f"{i['where']}: {i['problem']}" for i in must + could]
        judged = llm.generate_json(prompts.REVIEW_SYSTEM,
                                   prompts.review_prompt(title, keyword, content.review_text(body), guide_md,
                                                         found, previous),
                                   deadline, tier="pro", max_seconds=90, temperature=0.2)
        for key, bucket, cap in (("must", must, 4), ("could", could, 4)):
            for item in (judged.get(key) or [])[:cap] if isinstance(judged.get(key), list) else []:
                if isinstance(item, dict) and item.get("fix"):
                    bucket.append(_issue(item.get("where", ""), item.get("problem", ""), item.get("fix", "")))
    except (llm.LLMError, RuntimeError) as exc:
        print(f"[review] AI review skipped: {exc}")

    fingerprint = text_fingerprint(body)
    meta["review"] = {"for": fingerprint, "must": must[:10], "could": could[:6]}
    if not must:
        meta["reviewPassedFor"] = fingerprint
    notion.update_props(page_id, meta=meta)
    result.update({"must": must[:10], "could": could[:6], "passed": not must, "keyword": keyword,
                   "fixText": fix_list_text(title, keyword, must[:10], could[:6]) if must else ""})
    return result


def review_status(page_id: str) -> Dict[str, Any]:
    """Where a post stands. ok: may go live as is. stale: text changed since the last review."""
    props = notion.page_props(notion.get_page(page_id))
    meta = props["meta"]
    fingerprint = text_fingerprint(notion.read_page_markdown(page_id, lambda url, caption, hosted: url))
    if fingerprint in (meta.get("seoFor"), meta.get("reviewPassedFor"), meta.get("reviewBypassedFor")):
        return {"ok": True}
    review = meta.get("review") or {}
    if review.get("for") == fingerprint:
        return {"ok": False, "stale": False, "review": review, "title": props["title"],
                "keyword": content.one_line(meta.get("primaryKeyword")).lower()}
    return {"ok": False, "stale": True}


def bypass_review(page_id: str) -> None:
    """Amr chose to publish without fixing: remember it, for this exact text only."""
    props = notion.page_props(notion.get_page(page_id))
    meta = dict(props["meta"])
    meta["reviewBypassedFor"] = text_fingerprint(notion.read_page_markdown(page_id, lambda url, caption, hosted: url))
    notion.update_props(page_id, meta=meta)


def prepare_draft(page_id: str, deadline: Deadline, progress=lambda _msg: None) -> Dict[str, Any]:
    """Everything Mr. Blog does around a draft except the writing, for a post Amr wrote himself:
    tidy the page, SEO, fact check, internal links, title options and photo searches.
    Amr's words are never changed; links are only suggested."""
    page = notion.get_page(page_id)
    title = content.one_line(notion.page_props(page)["title"])
    tucked = notion.tuck_bot_notes(page_id)
    title_removed = notion.remove_title_heading(page_id, title)

    progress("🔍 SEO: finding what people search for and fitting it to your text...")
    seo = optimize_seo(page_id, deadline)

    props = notion.page_props(notion.get_page(page_id))
    body = notion.read_page_markdown(page_id, lambda url, caption, hosted: url)
    progress("🔎 Fact-checking names, numbers and dates...")
    facts = fact_check(title, body, deadline)
    links = suggest_links_out(title, body, content.slugify(props["slug"], fallback=content.slugify(title)), deadline)

    meta = dict(props["meta"])
    meta["preparedFor"] = text_fingerprint(body)
    meta["handWritten"] = True
    notion.update_props(page_id, meta=meta, extra={"Words": content.word_count(body)})
    return {
        "id": props["id"], "title": title, "url": props["url"], "seo": seo, "facts": facts, "links": links,
        "tucked": tucked, "titleRemoved": title_removed, "words": content.word_count(body),
        "titleOptions": content.string_list(meta.get("titleOptions"), limit=2),
        "checks": content.seo_report(title, _page_meta(props), body),
    }


def apply_links_out(page_id: str, links: List[Dict[str, str]]) -> List[str]:
    added = []
    for link in links:
        try:
            if notion.replace_text_in_page(page_id, link["find"], link["replace"]):
                added.append(link.get("title") or link["replace"])
        except RuntimeError:
            continue
    return added


def preview_key(page_id: str) -> str:
    """The secret part of a preview link: only the bot can make it, so drafts stay private."""
    secret = (config.TELEGRAM_WEBHOOK_SECRET or config.NOTION_TOKEN).encode()
    return hmac.new(secret, f"preview:{page_id.replace('-', '')}".encode(), hashlib.sha256).hexdigest()[:24]


def preview_url(page_id: str) -> str:
    return f"{config.SITE_URL}/blog/preview/?id={page_id.replace('-', '')}&key={preview_key(page_id)}"


def preview_file(page_id: str) -> str:
    """The draft as the exact post file the site publishes, read live from Notion, so the preview
    page looks like the real thing. Photos keep their Notion links (fine for an hour of viewing)."""
    props = notion.page_props(notion.get_page(page_id))
    title = content.one_line(props["title"])
    meta = _page_meta(props)
    body = notion.read_page_markdown(page_id, lambda url, caption, hosted: url, alts=meta.get("imageAlts"))
    cover = props["cover"]["url"] if props["cover"] else (str(meta["coverImage"]) if meta.get("coverImage") else None)
    return content.build_post_file(title, meta, body, notion_id=props["id"], cover_image=cover)


def publish(page_id: str, deadline: Optional[Deadline] = None) -> Dict[str, Any]:
    deadline = deadline or Deadline(120)
    page = notion.get_page(page_id)
    props = notion.page_props(page)
    title = content.one_line(props["title"])
    meta = _page_meta(props)

    wanted = content.slugify(props["slug"], fallback=content.slugify(title))
    slug, existing = _resolve_slug(wanted, props["id"], adopt=str(meta.get("adoptedFrom") or ""))

    files: Dict[str, bytes] = {}
    media_dir = f"public/blog-media/{slug}"
    dropped: List[str] = []
    def handle_image(url: str, caption: str, hosted: bool) -> Optional[str]:
        # Copy every image into the repo: Notion's links expire after an hour, and outside links
        # (other AI tools, image hosts) can expire or disappear too. Never publish a broken image.
        if url.startswith("/"):
            return url
        downloaded = _download_image(url)
        if not downloaded:
            dropped.append(caption or url[:60])
            return None
        data, ext = optimize_image(*downloaded)
        name = hashlib.sha1(data).hexdigest()[:12]
        files[f"{media_dir}/{name}.{ext}"] = data
        return f"/blog-media/{slug}/{name}.{ext}"

    body = notion.read_page_markdown(page_id, handle_image, alts=meta.get("imageAlts"))
    problems = content.validate_for_publish(title, slug, body)
    if problems:
        return {"ok": False, "problems": problems}

    cover_path = None
    if props["cover"]:
        cover_path = handle_image(props["cover"]["url"], title, props["cover"]["hosted"])
    elif meta.get("coverImage"):
        cover_path = str(meta["coverImage"])

    published_date = None
    if existing:
        published_date = content.parse_frontmatter(existing["text"]).get("date")

    post_file = content.build_post_file(
        title, meta, body, notion_id=props["id"], published_date=published_date, cover_image=cover_path
    )
    files[f"content/blog/{slug}.md"] = post_file.encode("utf-8")
    verb = "Update" if existing else "Publish"
    github.commit_files(files, f"{verb} blog post: {title}")

    live_url = f"{config.SITE_URL}/blog/{slug}"
    published_on = content.parse_frontmatter(post_file).get("date") or ""
    stored = dict(props["meta"])
    stored["seoLocked"] = True
    stored["preparedFor"] = text_fingerprint(body)  # the live text: later edits show up as changes
    if stored.get("seoFor") == text_fingerprint(body):
        stored["seoChosen"] = True  # the live text is the text the SEO was picked for
    notion.update_props(page_id, status="Published", slug=slug, meta=stored, extra={
        "Live URL": live_url,
        "Published Date": str(published_on)[:10],
        "Words": content.word_count(body),
        "SEO Score": seo_score({**meta, "title": title, "bodyMarkdown": body}),
    })
    social = str(meta.get("socialPost") or "").replace("[LINK]", live_url)
    return {
        "ok": True,
        "url": live_url,
        "title": title,
        "social": social,
        "updated": bool(existing),
        "images": len([p for p in files if p.startswith(media_dir)]),
        "droppedImages": dropped,
        "tags": content.string_list(meta.get("tags"), limit=5),
        "slug": slug,
        "indexUrls": index_urls(slug, meta),
        "description": str(meta.get("description") or ""),
        "body": body,
    }


def _clean_tags(raw: Any, limit: int) -> List[str]:
    tags: List[str] = []
    for item in content.string_list(raw, limit=10):
        word = re.sub(r"[^\w]", "", item.replace(" ", ""))
        if word and not word.isdigit() and f"#{word}".lower() not in (t.lower() for t in tags):
            tags.append(f"#{word}")
    return tags[:limit]


def trending_hashtags(title: str, description: str, tags: List[str], deadline: Deadline) -> Dict[str, List[str]]:
    """Hashtags people are using for this topic right now, found with a live Google search."""
    raw: Dict[str, Any] = {}
    if deadline.remaining() > 40:
        try:
            text = gemini.generate(prompts.HASHTAG_SYSTEM, prompts.hashtag_prompt(title, description, tags),
                                   deadline, search=True, max_seconds=30)["text"]
            match = re.search(r"\{.*\}", text, re.S)
            raw = json.loads(match.group(0)) if match else {}
        except (gemini.GeminiError, ValueError) as exc:
            print(f"[hashtags] {exc}")
    fallback = [t for t in tags if t]
    return {"x": _clean_tags(raw.get("x") or fallback, 2),
            "linkedin": _clean_tags(raw.get("linkedin") or fallback, 5)}


def _image_works(url: str) -> bool:
    try:
        resp = requests.get(url, stream=True, timeout=8, headers={"User-Agent": "MrBlogBot/1.0"})
        ok = resp.ok and resp.headers.get("Content-Type", "").startswith("image/")
        resp.close()
        return ok
    except requests.RequestException:
        return False


def broken_images(page_id: str) -> List[Dict[str, Any]]:
    """Photos in the draft whose links no longer load (links from other AI tools expire within minutes).
    Notion's own uploads and photos already on the site are fine."""
    site = config.SITE_URL.split("//", 1)[-1].replace("www.", "")
    broken = []
    for image in notion.image_blocks(page_id):
        url = image["url"]
        if image["hosted"] or url.startswith("/") or site in url:
            continue
        if not url or not _image_works(url):
            broken.append(image)
    return broken


def distribution_kit(title: str, description: str, body: str, url: str, deadline: Deadline,
                     fallback: str = "", tags: Optional[List[str]] = None) -> Dict[str, Any]:
    """LinkedIn post, 3-tweet X thread and a one-line share, written from the final published text."""
    try:
        kit = llm.generate_json(prompts.DISTRIBUTION_SYSTEM, prompts.distribution_prompt(title, description, body),
                                deadline, max_seconds=50)
    except llm.LLMError as exc:
        print(f"[distribution] {exc}")
        kit = {"linkedin": fallback}

    def fill(text: Any) -> str:
        return str(text or "").replace("[LINK]", url).strip()

    hashtags = trending_hashtags(title, description, tags or [], deadline)
    thread = [fill(t) for t in content.string_list(kit.get("xThread"), limit=4)]
    if thread and url not in " ".join(thread):
        thread[-1] = f"{thread[-1]}\n{url}"
    if thread and hashtags["x"]:
        # Hashtags go on the first post (the one people see), as long as it stays under X's 280 limit.
        tagged = f"{thread[0]}\n\n{' '.join(hashtags['x'])}"
        thread[0] = tagged if len(tagged) <= 280 else thread[0]
    linkedin = fill(kit.get("linkedin"))
    if linkedin and hashtags["linkedin"]:
        linkedin = f"{linkedin}\n\n{' '.join(hashtags['linkedin'])}"
    share = fill(kit.get("share")) or f"{title}\n{url}"
    if url not in share:
        share = f"{share} {url}"
    return {"linkedin": linkedin, "xThread": thread, "share": share, "hashtags": hashtags}


# ---------------------------------------------------------------------------
# Internal links from older posts to a new one
# ---------------------------------------------------------------------------

def _strip_links(text: str) -> str:
    return re.sub(r"\[([^\]]+)\]\((?:[^()\s]|\([^()\s]*\))+\)", r"\1", text)


def suggest_backlinks(new_slug: str, title: str, description: str, deadline: Deadline) -> List[Dict[str, str]]:
    """Proposes up to 3 edits that add a link to the new post from older posts. Nothing is changed yet."""
    new_url = f"/blog/{new_slug}"
    posts = [p for p in github.existing_posts(limit=30) if p["url"].rstrip("/") != new_url]
    if not posts:
        return []
    try:
        picks = llm.generate_json(prompts.BACKLINK_PICK_SYSTEM,
                                  prompts.backlink_pick_prompt(title, description, new_url, posts),
                                  deadline, max_seconds=30).get("picks")
    except llm.LLMError as exc:
        print(f"[backlinks] {exc}")
        return []
    by_url = {p["url"].rstrip("/"): p for p in posts}
    edits: List[Dict[str, str]] = []
    for url in content.string_list(picks, limit=3):
        post = by_url.get(url.rstrip("/"))
        if not post or deadline.remaining() < 60:
            continue
        old_slug = post["url"].rstrip("/").rsplit("/", 1)[-1]
        path = f"content/blog/{old_slug}.md"
        existing = github.get_file(path)
        if not existing:
            continue
        _, body = content.split_post(existing["text"])
        if new_url in body:
            continue  # already links to it
        try:
            edit = llm.generate_json(prompts.BACKLINK_EDIT_SYSTEM,
                                     prompts.backlink_edit_prompt(title, new_url, description, body),
                                     deadline, max_seconds=35)
        except llm.LLMError:
            continue
        find, replace = str(edit.get("find") or ""), str(edit.get("replace") or "")
        if edit.get("skip") or not find or body.count(find) != 1 or f"]({new_url})" not in replace:
            continue
        if abs(len(_strip_links(replace)) - len(find)) > 60 or find.lstrip().startswith("#"):
            continue  # too big a rewrite: links should be light touches
        edits.append({"path": path, "slug": old_slug, "title": post["title"], "find": find, "replace": replace})
    return edits


def apply_backlinks(edits: List[Dict[str, str]], new_title: str) -> Dict[str, List[str]]:
    """Commits the approved link edits in one commit and mirrors them into each post's Notion page,
    so a later republish from Notion keeps the link."""
    files: Dict[str, bytes] = {}
    applied, notion_missed = [], []
    for edit in edits:
        existing = github.get_file(edit["path"])
        if not existing or existing["text"].count(edit["find"]) != 1:
            continue
        files[edit["path"]] = existing["text"].replace(edit["find"], edit["replace"], 1).encode("utf-8")
        applied.append(edit["title"])
        notion_id = content.parse_frontmatter(existing["text"]).get("notionId")
        try:
            if not notion_id or not notion.replace_text_in_page(str(notion_id), edit["find"], edit["replace"]):
                notion_missed.append(edit["title"])
        except RuntimeError:
            notion_missed.append(edit["title"])
    if files:
        github.commit_files(files, f"Link older posts to: {new_title}")
    return {"applied": applied, "notion_missed": [t for t in notion_missed if t in applied]}


# ---------------------------------------------------------------------------
# Refresh: bring an older post up to date, in place
# ---------------------------------------------------------------------------

def refresh_post(slug: str, deadline: Deadline, progress) -> Dict[str, Any]:
    slug = content.slugify(slug)
    existing = github.get_file(f"content/blog/{slug}.md")
    if not existing:  # Telegram buttons cap their data at 64 bytes, so long slugs arrive cut short
        for post in github.existing_posts(limit=60):
            full = post["url"].rstrip("/").rsplit("/", 1)[-1]
            if full.startswith(slug):
                slug, existing = full, github.get_file(f"content/blog/{full}.md")
                break
    if not existing:
        raise RuntimeError(f"No published post at /blog/{slug}.")
    front, file_body = content.split_post(existing["text"])
    notion_id = str(front.get("notionId") or "")
    page_props: Optional[Dict[str, Any]] = None
    if notion_id:
        try:
            page_props = notion.page_props(notion.get_page(notion_id))
        except RuntimeError:
            page_props = None
    body = notion.read_page_markdown(notion_id) if page_props else file_body
    title = page_props["title"] if page_props else str(front.get("title") or slug)

    progress("🔎 Checking what has changed since this was written...")
    research = ""
    try:
        research = gemini.generate(prompts.REFRESH_RESEARCH_SYSTEM,
                                   prompts.refresh_research_prompt(title, str(front.get("updatedAt") or front.get("date") or ""), body),
                                   deadline, search=True, max_seconds=50)["text"]
    except gemini.GeminiError as exc:
        print(f"[refresh research] {exc}")
    if not research:
        raise RuntimeError("Couldn't research updates right now. Try /refresh again in a bit.")

    progress("✍️ Updating the post...")
    description = (page_props or {}).get("description") or str(front.get("description") or "")
    result = llm.generate_json(prompts.REVISER_SYSTEM,
                               prompts.revise_prompt(title, description, body, prompts.REFRESH_REQUEST + research),
                               deadline, tier="pro", max_seconds=120, temperature=0.5)
    new_body = re.sub(r"^#\s+", "## ", str(result.get("bodyMarkdown") or body).strip(), flags=re.MULTILINE)
    new_title = content.one_line(result.get("title")) or title
    new_description = content.one_line(result.get("description")) or description
    columns = {"Description": new_description, "Words": content.word_count(new_body)}

    if page_props:
        notion.replace_page_body(notion_id, notion.markdown_to_blocks(new_body))
        notion.update_props(notion_id, title=new_title, status="Draft", extra=columns)
        page = notion.get_page(notion_id)
    else:  # hand-written post: bring it into Notion so it can be edited and republished
        meta = {k: front[k] for k in ("primaryKeyword", "secondaryKeywords", "searchIntent", "cluster",
                                      "contentType", "tags", "coverImage", "coverAlt") if front.get(k)}
        meta.update({"description": new_description, "adoptedFrom": slug})
        page = notion.create_page(new_title, slug, "Draft", notion.markdown_to_blocks(new_body),
                                  primary_keyword=str(front.get("primaryKeyword") or ""),
                                  cluster=str(front.get("cluster") or ""), meta=meta, icon="🔄",
                                  extra={**columns, "Tags": front.get("tags") or []})
    return {"page": page, "title": new_title, "summary": content.one_line(result.get("changeSummary")),
            "body": new_body, "meta": {"description": new_description, "primaryKeyword": front.get("primaryKeyword", "")}}


def index_urls(slug: str, meta: Dict[str, Any]) -> List[str]:
    urls = [f"{config.SITE_URL}/blog/{slug}", f"{config.SITE_URL}/blog"]
    if meta.get("cluster"):
        urls.append(f"{config.SITE_URL}/blog/topic/{taxonomy_slug(str(meta['cluster']))}")
    return urls


def taxonomy_slug(name: str) -> str:
    """Mirror of taxonomySlug() in src/lib/blog.ts."""
    value = name.lower().replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", "-", value).strip("-")


# ---------------------------------------------------------------------------
# Ideas: capture a thought now, interview about it later
# ---------------------------------------------------------------------------

def create_idea(raw: str, deadline: Deadline) -> Dict[str, Any]:
    posts = github.existing_posts(limit=25)
    card = llm.generate_json(prompts.IDEA_SYSTEM, prompts.idea_prompt(raw, posts), deadline, max_seconds=40)
    title = content.one_line(card.get("title")) or content.one_line(raw)[:80] or "New idea"
    angle = content.one_line(card.get("angle"))
    questions = content.string_list(card.get("questions"), limit=6)
    body = "## Working Angle\n\n" + (angle or raw) + "\n\n## Raw note\n\n" + raw.strip()
    if questions:
        body += "\n\n## Questions to Explore with Mr. Blog\n\n" + "\n".join(f"- {q}" for q in questions)
    content_type = str(card.get("contentType") or "").strip().lower()
    page = notion.create_page(
        title, "", "Idea", notion.markdown_to_blocks(body),
        primary_keyword=content.one_line(card.get("primaryKeyword")),
        cluster=content.one_line(card.get("cluster")),
        icon="💡",
        extra={
            "Tags": content.string_list(card.get("tags"), limit=3),
            "Content Type": content_type if content_type in CONTENT_TYPES else "",
            "Priority": "Medium",
        },
    )
    return {"page": page, "title": title, "angle": angle, "questions": questions}


def idea_brief(page_id: str) -> Dict[str, str]:
    """Title and notes of an idea page, used to open an interview about it."""
    props = notion.page_props(notion.get_page(page_id))
    notes = notion.read_page_markdown(page_id)
    return {"id": props["id"], "title": props["title"], "keyword": props["primaryKeyword"], "notes": notes[:3000]}
