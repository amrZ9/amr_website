"""Claude client (optional): used for writing, editing and revising when ANTHROPIC_API_KEY is set."""

from typing import Any, Dict, Optional

from lib import config
from lib.tg import Deadline

# Server-side refusal fallback: if a model declines, the API re-runs the request on
# Anthropic's recommended substitute inside the same call. Haiku does not support it.
FALLBACK_BETA = "server-side-fallback-2026-07-01"


class ClaudeError(RuntimeError):
    pass


def enabled() -> bool:
    return bool(config.ANTHROPIC_API_KEY)


_CLIENT = None


def _client():
    global _CLIENT
    if _CLIENT is None:
        import anthropic  # imported lazily so the bot runs without it when Claude is off

        _CLIENT = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY, max_retries=1)
    return _CLIENT


def generate(
    system_prompt: str,
    user_prompt: str,
    deadline: Deadline,
    *,
    fast: bool = False,
    chat: bool = False,
    max_seconds: float = 150,
    max_tokens: int = 16000,
) -> Dict[str, Any]:
    """Returns {"text": str, "sources": [], "model": str}."""
    import anthropic

    if not enabled():
        raise ClaudeError("Claude is not configured.")
    remaining = deadline.remaining() - 10
    if remaining < 15:
        raise ClaudeError("Not enough time left for Claude.")

    model = config.CLAUDE_CHAT_MODEL if chat else config.CLAUDE_FAST_MODEL if fast else config.CLAUDE_MODEL
    params: Dict[str, Any] = {
        "model": model,
        "max_tokens": max_tokens,
        "system": system_prompt,
        "messages": [{"role": "user", "content": user_prompt}],
    }
    if chat:
        params["output_config"] = {"effort": "low"}  # quick, conversational replies
    elif not fast:
        params["output_config"] = {"effort": config.CLAUDE_EFFORT}
    if "haiku" not in model:
        params["betas"] = [FALLBACK_BETA]
        params["fallbacks"] = "default"

    try:
        client = _client().with_options(timeout=min(max_seconds, remaining))
        with client.beta.messages.stream(**params) as stream:
            message = stream.get_final_message()
    except anthropic.APIStatusError as exc:
        raise ClaudeError(f"Claude {exc.status_code}: {str(exc.message)[:200]}") from exc
    except anthropic.APIError as exc:  # timeouts, connection errors
        raise ClaudeError(f"Claude: {exc}") from exc

    if message.stop_reason == "refusal":
        raise ClaudeError("Claude declined this request.")
    text = "".join(block.text for block in message.content if block.type == "text").strip()
    if not text:
        raise ClaudeError(f"Claude returned an empty answer ({message.stop_reason}).")
    if message.stop_reason == "max_tokens":
        raise ClaudeError("Claude's answer was cut off (too long).")
    return {"text": text, "sources": [], "model": message.model}


def describe() -> Optional[str]:
    return f"{config.CLAUDE_MODEL} (effort {config.CLAUDE_EFFORT})" if enabled() else None
