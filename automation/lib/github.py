"""GitHub publisher. content/blog/<slug>.md is the single source of truth for the site."""

import base64
import re
from email.utils import parsedate_to_datetime
from typing import Any, Dict, List, Optional

import requests

from lib import config

API = "https://api.github.com"


_chosen: List[str] = []


def _token() -> str:
    """The first key that can write to the repository (keys may sit in more than one Vercel box)."""
    if _chosen:
        return _chosen[0]
    candidates = list(dict.fromkeys(getattr(config, "GITHUB_TOKENS", None) or [config.GITHUB_TOKEN]))
    for i, token in enumerate(candidates):
        try:
            resp = requests.get(f"{API}/repos/{config.GITHUB_REPO}", timeout=10, headers={
                "Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"})
            can_write = resp.ok and (resp.json().get("permissions") or {}).get("push")
            print(f"[github] key {i + 1} of {len(candidates)} on {config.GITHUB_REPO}: "
                  f"{resp.status_code}, can write: {bool(can_write)}")
            if can_write:
                _chosen.append(token)
                return token
        except requests.RequestException:
            pass
    return candidates[0] if candidates else ""


def _headers() -> Dict[str, str]:
    return {
        "Authorization": f"Bearer {_token()}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def _contents_url(path: str) -> str:
    if ".." in path.split("/") or path.startswith("/"):
        raise ValueError(f"Refusing unsafe repository path: {path}")
    return f"{API}/repos/{config.GITHUB_REPO}/contents/{path}"


def get_file(path: str) -> Optional[Dict[str, Any]]:
    """Returns {"sha", "text"} or None if the file does not exist."""
    resp = requests.get(_contents_url(path), headers=_headers(), params={"ref": config.GITHUB_BRANCH}, timeout=15)
    if resp.status_code == 404:
        return None
    if not resp.ok:
        raise RuntimeError(f"GitHub {resp.status_code}: {resp.text[:200]}")
    data = resp.json()
    text = base64.b64decode(data.get("content", "")).decode("utf-8", errors="replace") if data.get("content") else ""
    return {"sha": data["sha"], "text": text}


def _git(method: str, path: str, **kwargs: Any) -> Dict[str, Any]:
    resp = requests.request(
        method, f"{API}/repos/{config.GITHUB_REPO}/git/{path}", headers=_headers(), timeout=30, **kwargs
    )
    if not resp.ok:
        raise RuntimeError(f"GitHub {resp.status_code} on git/{path}: {resp.text[:200]}")
    return resp.json()


def commit_files(files: Dict[str, bytes], message: str) -> str:
    """Writes several files in ONE commit (one site rebuild). Returns the commit sha."""
    for path in files:
        _contents_url(path)  # path safety check
    ref = _git("GET", f"ref/heads/{config.GITHUB_BRANCH}")
    head_sha = ref["object"]["sha"]
    base_tree = _git("GET", f"commits/{head_sha}")["tree"]["sha"]
    tree = []
    for path, content in files.items():
        blob = _git("POST", "blobs", json={"content": base64.b64encode(content).decode("ascii"), "encoding": "base64"})
        tree.append({"path": path, "mode": "100644", "type": "blob", "sha": blob["sha"]})
    new_tree = _git("POST", "trees", json={"base_tree": base_tree, "tree": tree})
    commit = _git("POST", "commits", json={"message": message, "tree": new_tree["sha"], "parents": [head_sha]})
    _git("PATCH", f"refs/heads/{config.GITHUB_BRANCH}", json={"sha": commit["sha"]})
    return commit["sha"]


def existing_posts(limit: int = 40) -> List[Dict[str, str]]:
    """Published posts from the live RSS feed (one request): title, url, description.
    Used for internal links and to avoid writing the same post twice."""
    try:
        xml = requests.get(f"{config.SITE_URL}/rss.xml", timeout=8).text
    except requests.RequestException:
        return []
    posts = []
    for item in re.findall(r"<item>([\s\S]*?)</item>", xml)[:limit]:
        def field(name: str) -> str:
            m = re.search(rf"<{name}>([\s\S]*?)</{name}>", item)
            value = m.group(1).strip() if m else ""
            return (
                value.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"')
                .replace("&apos;", "'").replace("&amp;", "&")
            )
        link = field("link")
        date = ""
        try:
            date = parsedate_to_datetime(field("pubDate")).date().isoformat()
        except (TypeError, ValueError):
            pass
        posts.append({
            "date": date,
            "title": field("title"),
            "url": link.replace(config.SITE_URL, "") or link,
            "description": field("description"),
        })
    return posts
