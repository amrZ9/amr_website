"""Free SEO helpers: real search queries from Google Autocomplete, and IndexNow pings."""

import time
from typing import Dict, List

import requests

from lib import config
from lib.tg import Deadline

SUGGEST_URL = "https://suggestqueries.google.com/complete/search"
INDEXNOW_URL = "https://api.indexnow.org/indexnow"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; MrBlogBot/1.0)"}


def autocomplete(seed: str, timeout: float = 4) -> List[str]:
    try:
        resp = requests.get(
            SUGGEST_URL, params={"client": "firefox", "hl": "en", "q": seed}, headers=HEADERS, timeout=timeout
        )
        resp.raise_for_status()
        data = resp.json()
    except (requests.RequestException, ValueError):
        return []
    if isinstance(data, list) and len(data) > 1 and isinstance(data[1], list):
        return [str(s).strip() for s in data[1] if str(s).strip()]
    return []


def keyword_ideas(seeds: List[str], deadline: Deadline, limit: int = 18) -> List[str]:
    """What people actually type into Google around these seeds: each seed, plus
    'why/how/is' question variants, which surface FAQ-style queries."""
    queries: List[str] = []
    for seed in [s.strip().lower() for s in seeds if s.strip()][:3]:
        for variant in (seed, f"why {seed}", f"how {seed}", f"is {seed}"):
            if deadline.remaining() < 150:
                break
            for suggestion in autocomplete(variant):
                if suggestion.lower() not in (q.lower() for q in queries):
                    queries.append(suggestion)
    return queries[:limit]


def _wait_until_live(url: str, deadline: Deadline, budget: float) -> bool:
    """The site redeploys after the commit; poll until the new page answers 200."""
    stop = time.monotonic() + budget
    while time.monotonic() < stop and deadline.remaining() > 15:
        try:
            if requests.head(url, timeout=6, allow_redirects=True, headers=HEADERS).status_code == 200:
                return True
        except requests.RequestException:
            pass
        time.sleep(8)
    return False


def indexnow(urls: List[str], deadline: Deadline, wait_for: str = "", wait_budget: float = 120) -> Dict[str, object]:
    """Ping IndexNow (Bing, Yandex, Seznam, Naver...). Google does not use IndexNow; it
    finds new posts through the sitemap you submitted in Search Console."""
    if not config.INDEXNOW_KEY or not urls:
        return {"ok": False, "reason": "not configured"}
    live = _wait_until_live(wait_for, deadline, wait_budget) if wait_for else True
    if not live:
        return {"ok": False, "reason": "the page was not live yet"}
    host = config.SITE_URL.split("://", 1)[-1]
    payload = {
        "host": host,
        "key": config.INDEXNOW_KEY,
        "keyLocation": f"{config.SITE_URL}/{config.INDEXNOW_KEY}.txt",
        "urlList": urls,
    }
    try:
        resp = requests.post(INDEXNOW_URL, json=payload, timeout=10, headers={"Content-Type": "application/json"})
    except requests.RequestException as exc:
        return {"ok": False, "reason": str(exc)}
    # 200 = accepted, 202 = accepted, key validation pending.
    return {"ok": resp.status_code in (200, 202), "reason": f"HTTP {resp.status_code}"}
