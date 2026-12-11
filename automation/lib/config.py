"""Environment configuration for Mr. Blog."""

import os
import re


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


TELEGRAM_BOT_TOKEN = _env("TELEGRAM_BOT_TOKEN")
TELEGRAM_ALLOWED_CHAT_ID = _env("TELEGRAM_ALLOWED_CHAT_ID")


def _derived_webhook_secret() -> str:
    """Telegram echoes this secret in X-Telegram-Bot-Api-Secret-Token on every webhook call.
    By default it is derived from the bot token, so no extra setting is needed: only someone
    who already has the bot token could compute it. Set TELEGRAM_WEBHOOK_SECRET to override."""
    if not TELEGRAM_BOT_TOKEN:
        return ""
    import hashlib
    import hmac

    digest = hmac.new(TELEGRAM_BOT_TOKEN.encode(), b"mr-blog-webhook-secret", hashlib.sha256).hexdigest()
    return digest[:48]  # Telegram allows 1-256 chars of A-Z a-z 0-9 _ -


TELEGRAM_WEBHOOK_SECRET = _env("TELEGRAM_WEBHOOK_SECRET") or _derived_webhook_secret()

# Public hostname of this bot. Vercel provides VERCEL_PROJECT_PRODUCTION_URL automatically;
# BOT_PUBLIC_URL overrides it (e.g. a custom domain).
BOT_PUBLIC_URL = (_env("BOT_PUBLIC_URL") or _env("VERCEL_PROJECT_PRODUCTION_URL")).rstrip("/")

GEMINI_API_KEY = _env("GEMINI_API_KEY")
# Leave these empty: the bot asks Google which models your key can use and picks the newest.
# Set them only to pin a model. Fast model: interview replies, ideas. Pro: research, writing.
GEMINI_MODEL = _env("GEMINI_MODEL")
GEMINI_PRO_MODEL = _env("GEMINI_PRO_MODEL")
# Tried after the discovered models when one is missing, overloaded or rate-limited.
GEMINI_FALLBACK_MODELS = [
    m.strip()
    for m in _env("GEMINI_FALLBACK_MODELS", "gemini-flash-latest,gemini-2.5-flash").split(",")
    if m.strip()
]

# Optional: with an Anthropic key, Claude writes and edits the drafts (Gemini still does
# web research and voice notes), and each provider covers for the other when one is down.
ANTHROPIC_API_KEY = _env("ANTHROPIC_API_KEY")
CLAUDE_MODEL = _env("CLAUDE_MODEL", "claude-opus-5-5")
CLAUDE_FAST_MODEL = _env("CLAUDE_FAST_MODEL", "claude-haiku-5-5")
# The interview itself: a strong conversational model makes Mr. Blog a real sparring partner.
CLAUDE_CHAT_MODEL = _env("CLAUDE_CHAT_MODEL", "claude-sonnet-5-5")
# low | medium | high | xhigh | max: how hard Claude thinks before writing.
CLAUDE_EFFORT = _env("CLAUDE_EFFORT", "medium")

# Optional: with a Buttondown API key, new subscribers are also added to Buttondown and each
# published post becomes a draft newsletter there (you review and send it).
BUTTONDOWN_API_KEY = _env("BUTTONDOWN_API_KEY")

# Optional: Vercel sends "Authorization: Bearer <CRON_SECRET>" on cron calls when this is set.
CRON_SECRET = _env("CRON_SECRET")

# IndexNow: tells Bing, Yandex, Seznam and others about new posts right after publishing.
INDEXNOW_KEY = _env("INDEXNOW_KEY", "4bc422af65db198d3efe432978d8b375")
# Use Google Search grounding to gather facts before drafting ("0" to disable).
RESEARCH_ENABLED = _env("RESEARCH_ENABLED", "1") not in ("0", "false", "no", "")

NOTION_TOKEN = _env("NOTION_TOKEN")
NOTION_DATABASE_ID = _env("NOTION_DATABASE_ID")

# Vercel variable names are case-sensitive; accept the "Github_TOKEN" spelling too.
GITHUB_TOKEN = _env("GITHUB_TOKEN") or _env("Github_TOKEN")
GITHUB_REPO = _env("GITHUB_REPO", "amrZ9/amr_website")
# Every key we can find, the key box first. A key pasted into the repository box counts too;
# lib/github.py uses the first one that can actually write to the repository.
GITHUB_TOKENS = [t for t in (_env("GITHUB_TOKEN"), _env("Github_TOKEN")) if t]
_TOKEN_PREFIXES = ("github_pat_", "ghp_", "gho_", "ghs_")
if GITHUB_REPO.startswith(_TOKEN_PREFIXES):
    GITHUB_TOKENS.append(GITHUB_REPO)
# Accept "owner/name", a github.com link, or anything else (falls back to the site's repo).
_repo_match = re.search(r"(?:github\.com[/:])?([A-Za-z0-9-]+)/([A-Za-z0-9._-]+?)(?:\.git)?/?$", GITHUB_REPO)
GITHUB_REPO = (f"{_repo_match.group(1)}/{_repo_match.group(2)}"
               if _repo_match and not GITHUB_REPO.startswith(_TOKEN_PREFIXES) else "amrZ9/amr_website")
GITHUB_TOKEN = GITHUB_TOKEN or (GITHUB_TOKENS[0] if GITHUB_TOKENS else "")
GITHUB_BRANCH = _env("GITHUB_BRANCH", "main")

SITE_URL = _env("SITE_URL", "https://www.amrz9.com").rstrip("/")
AUTHOR_NAME = _env("AUTHOR_NAME", "Amr Ahmed A.Aziz")

# Whole-request time budget in seconds. Keep it a little under the Vercel
# function's maxDuration (see automation/vercel.json).
REQUEST_BUDGET_SECONDS = float(_env("REQUEST_BUDGET_SECONDS", "280"))


def missing_settings() -> list:
    required = {
        "TELEGRAM_BOT_TOKEN": TELEGRAM_BOT_TOKEN,
        "GEMINI_API_KEY": GEMINI_API_KEY,
        "NOTION_TOKEN": NOTION_TOKEN,
        "NOTION_DATABASE_ID": NOTION_DATABASE_ID,
        "GITHUB_TOKEN": GITHUB_TOKEN,
    }
    return [name for name, value in required.items() if not value]
