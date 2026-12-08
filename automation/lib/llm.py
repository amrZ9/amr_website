"""One entry point for text generation across providers.

- "pro" work (writing, editing, revising): Claude first when configured, then Gemini.
- "chat" (the interview): Claude Sonnet first when configured, then Gemini.
- "fast" work (ideas, keyword seeds, launch posts): Gemini first, then Claude.
Web research and voice notes stay on Gemini, which has Google Search and audio input.
If one provider is down, overloaded or refuses, the other answers.
"""

from typing import Any, Dict, List, Optional

from lib import claude, gemini
from lib.tg import Deadline


class LLMError(RuntimeError):
    pass


def generate(
    system_prompt: str,
    user_prompt: str,
    deadline: Deadline,
    *,
    tier: str = "fast",
    json_mode: bool = False,
    temperature: Optional[float] = None,
    max_seconds: float = 120,
) -> Dict[str, Any]:
    if json_mode:
        user_prompt += "\n\nReply with the JSON object only, no prose and no code fences."

    def via_gemini() -> Dict[str, Any]:
        return gemini.generate(
            system_prompt, user_prompt, deadline, tier="pro" if tier == "pro" else "flash",
            json_mode=json_mode, temperature=temperature, max_seconds=max_seconds,
        )

    def via_claude() -> Dict[str, Any]:
        return claude.generate(
            system_prompt, user_prompt, deadline, fast=tier == "fast", chat=tier == "chat",
            max_seconds=max_seconds + 30 if tier == "pro" else max_seconds,
        )

    order = [via_gemini]
    if claude.enabled():
        order = [via_claude, via_gemini] if tier in ("pro", "chat") else [via_gemini, via_claude]

    errors: List[str] = []
    for attempt in order:
        try:
            return attempt()
        except (gemini.GeminiError, claude.ClaudeError) as exc:
            print(f"[llm] {attempt.__name__} failed: {exc}")
            errors.append(str(exc))
    raise LLMError(" | ".join(errors) or "No model available.")


def generate_json(system_prompt: str, user_prompt: str, deadline: Deadline, **kwargs: Any) -> Dict[str, Any]:
    result = generate(system_prompt, user_prompt, deadline, json_mode=True, **kwargs)
    try:
        return gemini.parse_json(result["text"])
    except (gemini.GeminiError, ValueError) as exc:
        raise LLMError(f"The model did not return valid JSON ({result.get('model')}). Try again.") from exc
