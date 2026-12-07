"""Newsletter subscribers: saved in Notion (always) and Buttondown (when configured)."""

import re
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

import requests

from lib import config, notion

SLUG = "_subscribers"
EMAIL_RE = re.compile(r"^[^@\s<>\"']{1,64}@[A-Za-z0-9.-]{1,190}\.[A-Za-z]{2,24}$")
BUTTONDOWN = "https://api.buttondown.com/v1"
_recent: Dict[str, List[float]] = {}


def allowed_origins() -> List[str]:
    site = config.SITE_URL.rstrip("/")
    bare = site.replace("://www.", "://")
    www = bare.replace("://", "://www.")
    return list(dict.fromkeys([site, bare, www, "http://localhost:3000"]))


def rate_limited(ip: str, limit: int = 5, window: float = 3600) -> bool:
    now = time.time()
    hits = [t for t in _recent.get(ip, []) if now - t < window]
    _recent[ip] = hits + [now]
    return len(hits) >= limit


def _store() -> Tuple[Any, Dict[str, Any]]:
    pages = notion.find_by_slug(SLUG)
    if pages:
        return pages[0]["id"], notion.page_props(pages[0])["meta"]
    return None, {}


def all_subscribers() -> List[Dict[str, str]]:
    return list(_store()[1].get("emails", []))


def add(email: str, source: str) -> Dict[str, Any]:
    email = email.strip().lower()
    if len(email) > 254 or not EMAIL_RE.match(email):
        return {"ok": False, "error": "Please enter a valid email address."}
    page_id, data = _store()
    emails = data.setdefault("emails", [])
    if any(e.get("email") == email for e in emails):
        return {"ok": True, "new": False, "count": len(emails)}
    emails.append({"email": email, "date": datetime.now(timezone.utc).date().isoformat(), "source": source[:120]})
    if page_id:
        notion.update_props(page_id, meta=data)
    else:
        notion.create_page("📬 Newsletter subscribers (Mr. Blog)", SLUG, "Archived", [], meta=data, icon="📬")
    if config.BUTTONDOWN_API_KEY:
        try:
            requests.post(f"{BUTTONDOWN}/subscribers", timeout=10,
                          headers={"Authorization": f"Token {config.BUTTONDOWN_API_KEY}"},
                          json={"email_address": email, "referrer_url": source[:200]})
        except requests.RequestException as exc:
            print(f"[buttondown] {exc}")
    return {"ok": True, "new": True, "count": len(emails)}


def draft_newsletter(title: str, description: str, url: str) -> bool:
    """Create a draft (never sent automatically) in Buttondown for a newly published post."""
    if not config.BUTTONDOWN_API_KEY:
        return False
    body = f"{description}\n\n[Read the full post →]({url})"
    try:
        resp = requests.post(f"{BUTTONDOWN}/emails", timeout=10,
                             headers={"Authorization": f"Token {config.BUTTONDOWN_API_KEY}"},
                             json={"subject": title, "body": body, "status": "draft"})
        return resp.ok
    except requests.RequestException:
        return False
