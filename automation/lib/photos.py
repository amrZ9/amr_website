"""Free, properly licensed photos for a post, from Openverse (Wikimedia Commons, Flickr and other
open collections). No API key needed. Only licenses that allow use on any website are returned,
and each photo comes with the credit line its license asks for."""

from typing import Any, Dict, List

import requests

SEARCH_URL = "https://api.openverse.org/v1/images/"
HEADERS = {"User-Agent": "MrBlogBot/1.0 (personal blog cover finder)"}
MIN_WIDTH = 1000  # big enough for a cover


def _variants(queries: List[str]) -> List[str]:
    """Openverse matches short searches far better than long phrases ("cinema audience watching a big
    screen" finds nothing, "cinema audience" finds plenty), so also try the first two and last two words."""
    out: List[str] = []
    for query in [q.strip() for q in queries if q and q.strip()][:4]:
        words = query.split()
        for variant in (query, " ".join(words[:2]), " ".join(words[-2:])):
            if variant and variant.lower() not in (o.lower() for o in out):
                out.append(variant)
    return out[:8]


def search(queries: List[str], limit: int = 4, timeout: float = 8) -> List[Dict[str, Any]]:
    photos: List[Dict[str, Any]] = []
    seen = set()
    for query in _variants(queries):
        try:
            resp = requests.get(
                SEARCH_URL,
                params={"q": query, "page_size": 12, "license_type": "commercial", "mature": "false"},
                headers=HEADERS, timeout=timeout,
            )
            resp.raise_for_status()
            results = resp.json().get("results") or []
        except (requests.RequestException, ValueError) as exc:
            print(f"[photos] search failed for {query!r}: {exc}")
            continue
        for item in results:
            url = item.get("url")
            if not url or url in seen or int(item.get("width") or 0) < MIN_WIDTH:
                continue
            seen.add(url)
            photos.append(_photo(item))
            if len(photos) >= limit:
                return photos
    return photos


def _photo(item: Dict[str, Any]) -> Dict[str, Any]:
    license_name = f"CC {str(item.get('license') or '').upper()} {item.get('license_version') or ''}".strip()
    if str(item.get("license")).lower() in ("cc0", "pdm"):
        license_name = "public domain"
    title = str(item.get("title") or "Photo").strip()[:80]
    creator = str(item.get("creator") or "").strip()[:60]
    return {
        "url": item["url"],
        "thumb": item.get("thumbnail") or item["url"],
        "title": title,
        "creator": creator,
        "license": license_name,
        "source": item.get("foreign_landing_url") or item["url"],
    }


def credit_line(photo: Dict[str, Any]) -> str:
    """The attribution the license asks for, as a Markdown line for the end of the post."""
    by = f" by {photo['creator']}" if photo.get("creator") else ""
    return f"*Cover photo: [{photo['title']}]({photo['source']}){by}, {photo['license']}.*"
