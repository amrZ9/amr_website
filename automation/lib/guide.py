"""Amr's writing guide: a page in Notion that Mr. Blog reads every time he writes.

Amr can edit it in Notion at any time. Mr. Blog adds to two sections himself: the ban list
and what he learned from Amr's edits. If Notion can't be reached, the built-in copy is used.
"""

import re
import time
from typing import List, Optional, Tuple

from lib import notion

SLUG = "_writing_guide"
TITLE = "✍️ How Mr. Blog writes (edit me)"
VOICE_HEADING = "## Amr's voice"
BAN_HEADING = "## Ban list"
LEARNED_HEADING = "## Learned from Amr's edits"

DEFAULT_GUIDE = f"""
This page is Mr. Blog's writing guide. He reads it every time he writes or checks a draft.
Change anything here and the next draft follows it.

## What a piece is for
Someone who reads it should get something they couldn't get anywhere else: a call they can hold Amr to,
a personal moment that makes the point land, or an angle nobody else is covering. It should sound like a
person who knows the subject and has a real opinion, never like a report or a marketing memo.
The material can come from anywhere: Amr's messages, his chats with other AIs, a friend's take, research.
It doesn't have to be in Amr's own words, but it has to be his view.

## The structure
1. Hook (1-3 lines): a personal moment, a surprising fact, or the bold call. Never a summary, a definition or a question to the reader.
2. The take, said plainly, by the second paragraph: what Amr thinks, in one sentence.
3. Catch-up: the least context someone new needs (who, what, when), told fast and as a story. Insiders skim it.
4. The case: 2-4 moves. Each one is a point plus proof (a fact, a name, a number, a scene) plus why it matters. They build, and each section pulls into the next.
5. The other side: the strongest counter-argument, taken seriously, then answered or conceded.
6. The payoff: the call, the prediction, what to watch for, or the question it leaves. Something people want to reply to or send to a friend.
"I" shows up at least at the hook, the take and the payoff.

## Honesty rules
- Only opinions Amr agreed with somewhere in the material. When sources disagree, his side wins.
- Only experiences and feelings he actually expressed. Never invent a story, a friend, a number or a quote.
- Material from other AIs or people is rewritten in Amr's voice. Never "ChatGPT said" or "as Instinct put it".
- Facts from research are named ("according to Variety") and only used when they are solid.

## Reader tests (every draft must pass)
- Newcomer test: someone who never heard of this can follow it.
- Insider test: a fan of the topic finds at least one thing they haven't read elsewhere.
- 3-second test: the first three lines give a reason to keep reading.
- So-what test: the ending gives a payoff, not a shrug or a summary.
- Title test: useful, urgent, unique and specific. Not clever, not vague.
- Length follows the material. Cut repetition; never pad.

{VOICE_HEADING}
How Amr actually talks, from his own messages:
- He talks to the subject directly and calls people out: "where is your work?!", "come on".
- He backs a claim with a quick run of concrete names and reasons (the return of RDJ, Doom, the old X-Men).
- He admits his own experience plainly: "I personally forgot there was a Dune movie coming out."
- He thinks in stakes and scale: "it's a billion-dollar project", "it's a cultural fight", "a huge gamble".
- He asks the real question out loud ("so why did that disappear?") and then answers it.
- He is emotional and honest, sometimes funny, never corporate.
In the article: clean, correct English (no typos), short paragraphs, the same directness and energy.
Rhetorical questions are fine when he answers them. A strong verdict beats a balanced shrug.

{BAN_HEADING}
- "Key takeaways" sections in opinion pieces
- "lessons for founders", "growth marketers", "community-led growth", "owning your narrative"
- "reactive engine", "surrendering the news cycle", "content engine"
- "fundamental truth", "ultimately", "at the end of the day", "in today's world"
- "masterpiece" and "juggernaut" as filler praise
- Opening with "Comparing X to Y is..." or any summary of the debate

{LEARNED_HEADING}
(Mr. Blog adds notes here after comparing his drafts with what Amr published.)
""".strip()

_CACHE: Tuple[float, str, Optional[str]] = (0.0, "", None)
CACHE_SECONDS = 300


def load() -> Tuple[str, Optional[str]]:
    """(guide markdown, Notion page id). Creates the page on first use."""
    global _CACHE
    if _CACHE[1] and time.monotonic() - _CACHE[0] < CACHE_SECONDS:
        return _CACHE[1], _CACHE[2]
    try:
        pages = notion.find_by_slug(SLUG)
        if pages:
            page_id = pages[0]["id"]
            text = notion.read_page_markdown(page_id).strip() or DEFAULT_GUIDE
        else:
            page = notion.create_page(TITLE, SLUG, "Archived", notion.markdown_to_blocks(DEFAULT_GUIDE), icon="✍️")
            page_id, text = page["id"], DEFAULT_GUIDE
    except RuntimeError as exc:
        print(f"[guide] using the built-in copy: {exc}")
        return DEFAULT_GUIDE, None
    _CACHE = (time.monotonic(), text, page_id)
    return text, page_id


def section(md: str, heading: str) -> str:
    match = re.search(rf"^{re.escape(heading)}\s*$(.*?)(?=^## |\Z)", md, flags=re.MULTILINE | re.DOTALL)
    return match.group(1).strip() if match else ""


def banned_phrases(md: str) -> List[str]:
    """Quoted phrases from the ban list, for the automatic check."""
    phrases: List[str] = []
    for line in section(md, BAN_HEADING).splitlines():
        phrases += [p.strip() for p in re.findall(r'"([^"]{3,60})"', line)]
    return phrases


def banned_hits(body: str, md: str) -> List[str]:
    lower = body.lower()
    return [p for p in banned_phrases(md) if p.lower() in lower]


def add_learnings(voice_notes: List[str], banned: List[str]) -> bool:
    """Append new notes under the learned section and new phrases to the ban list."""
    global _CACHE
    md, page_id = load()
    if not page_id or not (voice_notes or banned):
        return False
    known = md.lower()
    new_notes = [n for n in voice_notes if n and n.lower() not in known]
    new_bans = [b for b in banned if b and b.lower() not in known]
    if not (new_notes or new_bans):
        return False
    if new_bans:
        md = _append_to_section(md, BAN_HEADING, [f'- "{b}"' for b in new_bans])
    if new_notes:
        md = _append_to_section(md, LEARNED_HEADING, [f"- {n}" for n in new_notes])
    notion.replace_page_body(page_id, notion.markdown_to_blocks(md))
    _CACHE = (time.monotonic(), md, page_id)
    return True


def _append_to_section(md: str, heading: str, lines: List[str]) -> str:
    if heading not in md:
        return f"{md.rstrip()}\n\n{heading}\n" + "\n".join(lines)
    start = md.index(heading)
    nxt = md.find("\n## ", start + len(heading))
    end = len(md) if nxt == -1 else nxt
    block = md[start:end].rstrip()
    block = re.sub(r"\n\(Mr\. Blog adds notes here[^\n]*\)", "", block)
    return md[:start] + block + "\n" + "\n".join(lines) + ("\n" + md[end:] if nxt != -1 else "\n")
