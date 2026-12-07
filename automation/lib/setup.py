"""Self-setup: the bot registers its own Telegram webhook (with the secret) and command menu.

Runs automatically, so nothing has to be done by hand after a deploy:
- on any GET to /api/telegram (e.g. opening the URL, or Vercel's deploy check), and
- when a POST arrives without the right secret (e.g. Telegram still using an old webhook
  registered before the secret existed). Telegram keeps those updates and redelivers them
  once the new webhook is in place, so no message is lost.
Registering is idempotent and can only ever point Telegram at this bot's own production URL.
"""

import time
from typing import Any, Dict, Optional

import requests

from lib import config

API = "https://api.telegram.org"
COMMANDS = [
    {"command": "new", "description": "Start a fresh topic"},
    {"command": "idea", "description": "Save an idea for later"},
    {"command": "ideas", "description": "Pick a saved idea to write about"},
    {"command": "draft", "description": "Write the article from our conversation"},
    {"command": "revise", "description": "Revise the latest draft"},
    {"command": "drafts", "description": "List unpublished drafts"},
    {"command": "subscribers", "description": "Newsletter subscribers"},
    {"command": "refresh", "description": "Update an older post with current facts"},
    {"command": "cancel", "description": "Stop waiting for revision notes"},
    {"command": "status", "description": "Check the bot's setup"},
    {"command": "help", "description": "How Mr. Blog works"},
]
MIN_INTERVAL = 60  # seconds between registrations per running instance
_last_attempt = 0.0


def webhook_url(host_header: Optional[str] = None) -> Optional[str]:
    host = config.BOT_PUBLIC_URL or (host_header or "").strip()
    if not host:
        return None
    host = host.replace("https://", "").replace("http://", "").rstrip("/")
    return f"https://{host}/api/telegram"


def _call(method: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    try:
        return requests.post(f"{API}/bot{config.TELEGRAM_BOT_TOKEN}/{method}", json=payload, timeout=10).json()
    except (requests.RequestException, ValueError) as exc:
        return {"ok": False, "description": str(exc)}


def ensure_webhook(host_header: Optional[str] = None, force: bool = False) -> Dict[str, Any]:
    """Point Telegram at this bot with the webhook secret. Throttled per instance."""
    global _last_attempt
    if not config.TELEGRAM_BOT_TOKEN:
        return {"ok": False, "description": "TELEGRAM_BOT_TOKEN is not set"}
    url = webhook_url(host_header)
    if not url:
        return {"ok": False, "description": "Cannot work out this bot's public URL; set BOT_PUBLIC_URL"}
    now = time.monotonic()
    if not force and now - _last_attempt < MIN_INTERVAL:
        return {"ok": True, "description": "recently registered", "url": url}
    _last_attempt = now

    result = _call("setWebhook", {
        "url": url,
        "secret_token": config.TELEGRAM_WEBHOOK_SECRET,
        "allowed_updates": ["message", "callback_query"],
        "max_connections": 1,  # one update at a time keeps the interview transcript in order
    })
    _call("setMyCommands", {"commands": COMMANDS})
    return {**result, "url": url}


def sync_commands() -> None:
    _call("setMyCommands", {"commands": COMMANDS})


def webhook_info() -> Dict[str, Any]:
    data = _call("getWebhookInfo", {})
    return data.get("result") or {}
