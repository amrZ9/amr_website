"""Gemini API client: model fallback, time budgets, JSON parsing, search grounding."""

import base64
import json
import re
import time
from typing import Any, Dict, List, Optional, Tuple

import requests

from lib import config
from lib.tg import Deadline

BASE = "https://generativelanguage.googleapis.com/v1beta"
ENDPOINT = BASE + "/models/{model}:generateContent"
# Status codes worth retrying on another model.
FALLBACK_STATUSES = {404, 429, 500, 502, 503, 504}
# Overloaded or rate-limited: worth one quick retry on the same model first.
RETRY_SAME_STATUSES = {503}  # a 429 means this model's quota is used up: retrying only burns more of it
NOT_TEXT_MODELS = ("tts", "image", "audio", "live", "embedding", "aqa", "vision", "thinking-exp", "learnlm", "gemma")


class GeminiError(RuntimeError):
    pass


_DISCOVERED: Optional[Dict[str, List[str]]] = None
# Models this key cannot use (404 / "no longer available"): skipped for the life of the instance.
_DEAD: set = set()
# Models whose daily free quota ran out: name -> when. Skipped for an hour, then tried again.
_EXHAUSTED: Dict[str, float] = {}
EXHAUSTED_FOR_SECONDS = 3600


def _exhausted(name: str) -> bool:
    when = _EXHAUSTED.get(name)
    if when and time.time() - when < EXHAUSTED_FOR_SECONDS:
        return True
    _EXHAUSTED.pop(name, None)
    return False


def _version_key(name: str) -> Tuple[float, int]:
    """Sort key: higher version first, stable before preview/experimental."""
    match = re.search(r"gemini-(\d+(?:\.\d+)?)", name)
    version = float(match.group(1)) if match else 0.0
    unstable = 1 if re.search(r"preview|exp|latest", name) else 0
    return (-version, unstable)


def discover_models() -> Dict[str, List[str]]:
    """Ask the API which models this key can use, so new Gemini releases are picked up
    without changing settings. Returns {"flash": [...], "pro": [...]}, best first."""
    global _DISCOVERED
    if _DISCOVERED is not None:
        return _DISCOVERED
    found: Dict[str, List[str]] = {"flash": [], "pro": [], "lite": []}
    try:
        resp = requests.get(
            f"{BASE}/models", params={"pageSize": 1000},
            headers={"x-goog-api-key": config.GEMINI_API_KEY}, timeout=8,
        )
        resp.raise_for_status()
        for model in resp.json().get("models", []):
            name = str(model.get("name", "")).removeprefix("models/")
            if "generateContent" not in (model.get("supportedGenerationMethods") or []):
                continue
            if not name.startswith("gemini-") or any(tag in name for tag in NOT_TEXT_MODELS):
                continue
            if "flash" in name and "lite" in name:
                found["lite"].append(name)
            elif "flash" in name:
                found["flash"].append(name)
            elif "pro" in name:
                found["pro"].append(name)
        for key in found:
            found[key].sort(key=_version_key)
    except (requests.RequestException, ValueError) as exc:
        print(f"[gemini] model discovery failed: {exc}")
    _DISCOVERED = found
    return found


def _models(primary: Optional[str], tier: str) -> List[str]:
    """Order: the requested and configured models, the best discovered models of this tier,
    then the best of the other tier (a flash answer beats no answer), then static fallbacks.
    Models already known to be unavailable to this key are skipped."""
    found = discover_models()
    other = "flash" if tier == "pro" else "pro"
    configured = [config.GEMINI_PRO_MODEL] if tier == "pro" else [config.GEMINI_MODEL]
    # Flash-Lite comes last: weaker, but each model has its own free daily allowance,
    # so it keeps Mr. Blog answering after the bigger models' quotas run out.
    lite = [*found.get("lite", [])[:2], "gemini-flash-lite-latest"]
    candidates = [primary, *configured, *found[tier][:2], *found[other][:2], *config.GEMINI_FALLBACK_MODELS, *lite]
    ordered: List[str] = []
    for model in candidates:
        if model and model not in ordered and model not in _DEAD and not _exhausted(model):
            ordered.append(model)
    return ordered[:8]


def generate(
    system_prompt: str,
    user_prompt: str,
    deadline: Deadline,
    *,
    model: Optional[str] = None,
    json_mode: bool = False,
    media: Optional[Tuple[bytes, str]] = None,
    search: bool = False,
    temperature: Optional[float] = None,
    max_seconds: float = 120,
    tier: str = "flash",
) -> Dict[str, Any]:
    """Returns {"text": str, "sources": [{"title", "uri"}], "model": str}."""
    parts: List[Dict[str, Any]] = []
    if media:
        data, mime = media
        parts.append({"inline_data": {"mime_type": mime, "data": base64.b64encode(data).decode("ascii")}})
    parts.append({"text": user_prompt})

    body: Dict[str, Any] = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": parts}],
    }
    gen_config: Dict[str, Any] = {}
    if json_mode:
        gen_config["response_mime_type"] = "application/json"
    if temperature is not None:
        gen_config["temperature"] = temperature
    if gen_config:
        body["generationConfig"] = gen_config
    if search:
        body["tools"] = [{"google_search": {}}]

    headers = {"Content-Type": "application/json", "x-goog-api-key": config.GEMINI_API_KEY}
    last_error = "no model available"

    attempts = 0
    names = _models(model, tier)
    if not names and _EXHAUSTED:
        raise GeminiError("All Gemini models failed. Last error: 429 daily quota")
    for name in names:
        if attempts >= 10:
            break
        resp = None
        for retry in range(3):
            remaining = deadline.remaining() - 8  # leave time to report back to Telegram
            if remaining < 8:
                raise GeminiError("Ran out of time before Gemini answered. Try again, or use a shorter conversation.")
            attempts += 1
            try:
                resp = requests.post(
                    ENDPOINT.format(model=name), headers=headers, json=body, timeout=min(max_seconds, remaining)
                )
            except requests.Timeout:
                last_error, resp = f"{name} timed out", None
                break
            except requests.RequestException as exc:
                last_error, resp = f"{name}: {exc}", None
                break
            # Overloaded: wait and try the same model again (2s, then 5s) while there is time.
            if resp.status_code in RETRY_SAME_STATUSES and retry < 2 and deadline.remaining() > 45:
                time.sleep(2 if retry == 0 else 5)
                continue
            break
        if resp is None:
            continue
        if resp.status_code == 429:
            # Free-tier quotas are per model: move straight on to the next one. A used-up daily
            # quota will not come back for hours, so skip that model for the rest of this run.
            daily = "perday" in resp.text.lower().replace("_", "")
            if daily:
                _EXHAUSTED[name] = time.time()
            last_error = f"{name} → 429 {'daily quota' if daily else 'rate limit'}"
            print(f"[gemini] {last_error}: {resp.text[:300]}")
            continue
        if resp.status_code in (400, 403, 404) and _unavailable(resp.text):
            _DEAD.add(name)
            last_error = f"{name} is not available to this key"
            print(f"[gemini] {last_error}")
            continue
        if resp.status_code in FALLBACK_STATUSES:
            last_error = f"{name} → {resp.status_code}: {resp.text[:200]}"
            print(f"[gemini] {last_error}")
            continue
        if not resp.ok:
            raise GeminiError(f"Gemini {resp.status_code}: {resp.text[:250]}")

        payload = resp.json()
        candidates = payload.get("candidates") or []
        if not candidates:
            reason = (payload.get("promptFeedback") or {}).get("blockReason", "no candidates")
            raise GeminiError(f"Gemini returned nothing ({reason}).")
        candidate = candidates[0]
        text = "".join(p.get("text", "") for p in (candidate.get("content") or {}).get("parts", []) if not p.get("thought"))
        if not text.strip():
            raise GeminiError(f"Gemini returned an empty answer ({candidate.get('finishReason', 'unknown')}).")

        sources = []
        for chunk in (candidate.get("groundingMetadata") or {}).get("groundingChunks", []) or []:
            web = chunk.get("web") or {}
            if web.get("uri"):
                sources.append({"title": web.get("title", ""), "uri": web["uri"]})
        return {"text": text.strip(), "sources": sources, "model": name}

    raise GeminiError(f"All Gemini models failed. Last error: {last_error}")


def _unavailable(body: str) -> bool:
    text = body.lower()
    return any(s in text for s in ("not found", "no longer available", "is not supported", "not available"))


def friendly(exc: Exception) -> str:
    """Short, human error text for Telegram instead of raw API JSON."""
    text = str(exc)
    if "503" in text or "high demand" in text.lower() or "UNAVAILABLE" in text:
        return "Google's Gemini models are overloaded right now (their side, not yours)."
    if "daily quota" in text:
        return ("Today's free Gemini allowance is used up. It resets at midnight US Pacific time. "
                "(With the Claude key added, Mr. Blog would keep talking when this happens.)")
    if "429" in text:
        return "Gemini is getting too many requests right now. Wait a minute and try again."
    return text[:300]


def parse_json(text: str) -> Dict[str, Any]:
    """Parse a JSON object even if the model wrapped it in fences or prose."""
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.DOTALL)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start != -1 and end > start:
            return json.loads(cleaned[start : end + 1])
        raise GeminiError("Gemini did not return valid JSON. Try again.")


def generate_json(system_prompt: str, user_prompt: str, deadline: Deadline, **kwargs: Any) -> Dict[str, Any]:
    result = generate(system_prompt, user_prompt, deadline, json_mode=True, **kwargs)
    return parse_json(result["text"])
