"""Safe multi-provider AI routing for JARVIS (stdlib-only).

For a zero-API-fee setup, enable JARVIS_AI_FREE_ONLY=true and run Ollama on the same machine as the JARVIS gateway. Otherwise, optional provider keys can enable hosted providers. Credentials are never returned.
"""
from __future__ import annotations

import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

def _timeout_seconds() -> int:
    """Bound network waits even when deployment environment variables are malformed."""
    try:
        value = int(os.getenv("JARVIS_AI_TIMEOUT_SECONDS", "45"))
    except (TypeError, ValueError):
        return 45
    return min(120, max(1, value))


def _request_json(url: str, payload: dict, headers: dict) -> dict:
    req = Request(url, data=json.dumps(payload).encode("utf-8"),
                  headers={"Content-Type": "application/json", **headers}, method="POST")
    with urlopen(req, timeout=_timeout_seconds()) as response:
        data = json.loads(response.read().decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Provider returned a non-object JSON response")
    return data


def _openai_compatible(base_url: str, key: str, model: str, system: str, message: str) -> str:
    data = _request_json(
        base_url.rstrip("/") + "/chat/completions",
        {"model": model, "messages": [{"role": "system", "content": system},
                                       {"role": "user", "content": message}],
         "temperature": 0.3, "max_tokens": 1200},
        {"Authorization": "Bearer " + key},
    )
    choices = data.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        raise ValueError("Provider returned an invalid choices structure")
    message_data = choices[0].get("message")
    answer = message_data.get("content") if isinstance(message_data, dict) else None
    if not isinstance(answer, str):
        raise ValueError("Provider returned an invalid answer")
    return answer

def _anthropic(key: str, model: str, system: str, message: str) -> str:
    data = _request_json(
        os.getenv("ANTHROPIC_BASE_URL", "https://api.anthropic.com").rstrip("/") + "/v1/messages",
        {"model": model, "system": system, "messages": [{"role": "user", "content": message}],
         "max_tokens": 1200, "temperature": 0.3},
        {"x-api-key": key, "anthropic-version": "2023-06-01"},
    )
    blocks = data.get("content", [])
    if not isinstance(blocks, list):
        raise ValueError("Provider returned an invalid content structure")
    return "".join(part.get("text", "") for part in blocks
                   if isinstance(part, dict) and part.get("type") == "text"
                   and isinstance(part.get("text"), str))

def _cohere(key: str, model: str, system: str, message: str) -> str:
    data = _request_json(
        os.getenv("COHERE_BASE_URL", "https://api.cohere.com/v2").rstrip("/") + "/chat",
        {"model": model, "messages": [{"role": "system", "content": system},
                                      {"role": "user", "content": message}],
         "max_tokens": 1200, "temperature": 0.3},
        {"Authorization": "Bearer " + key},
    )
    msg = data.get("message", {})
    blocks = msg.get("content", []) if isinstance(msg, dict) else []
    if not isinstance(blocks, list):
        raise ValueError("Provider returned an invalid Cohere content structure")
    return "".join(part.get("text", "") for part in blocks
                   if isinstance(part, dict) and isinstance(part.get("text"), str))


def _cloudflare(key: str, account_id: str, model: str, system: str, message: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_-]{8,128}", account_id):
        raise ValueError("Cloudflare account ID is invalid")
    base = "https://api.cloudflare.com/client/v4/accounts/" + account_id + "/ai/v1"
    return _openai_compatible(base, key, model, system, message)

def _enabled(name: str) -> bool:
    return os.getenv(name, "false").strip().lower() in ("1", "true", "yes", "on")

def _configured_providers():
    free_only = _enabled("JARVIS_AI_FREE_ONLY")
    ollama_url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1")
    ollama_model = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b")
    gemini_model = "gemini-2.5-flash" if free_only else os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    groq_model = "openai/gpt-oss-120b" if free_only else os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
    openrouter_model = "openrouter/free" if free_only else os.getenv("OPENROUTER_MODEL", "openrouter/free")
    mistral_model = "ministral-8b-latest" if free_only else os.getenv("MISTRAL_MODEL", "ministral-8b-latest")
    gemini_key = os.getenv("GEMINI_API_KEY", os.getenv("GOOGLE_API_KEY", ""))
    groq_key = os.getenv("GROQ_API_KEY", "")
    openrouter_key = os.getenv("OPENROUTER_API_KEY", "")
    mistral_key = os.getenv("MISTRAL_API_KEY", "")
    cloudflare_key = os.getenv("CLOUDFLARE_API_TOKEN", "")
    cloudflare_account = os.getenv("CLOUDFLARE_ACCOUNT_ID", "")
    cohere_key = os.getenv("COHERE_API_KEY", "")
    providers = {
        "ollama": {"key": "local", "model": ollama_model,
            "call": lambda system, message: _openai_compatible(ollama_url, "ollama", ollama_model, system, message)},
        "gemini": {"key": gemini_key, "model": gemini_model,
            "call": lambda system, message: _openai_compatible("https://generativelanguage.googleapis.com/v1beta/openai", gemini_key, gemini_model, system, message)},
        "groq": {"key": groq_key, "model": groq_model,
            "call": lambda system, message: _openai_compatible("https://api.groq.com/openai/v1", groq_key, groq_model, system, message)},
        "openrouter": {"key": openrouter_key, "model": openrouter_model,
            "call": lambda system, message: _openai_compatible("https://openrouter.ai/api/v1", openrouter_key, openrouter_model, system, message)},
        "mistral": {"key": mistral_key, "model": mistral_model,
            "call": lambda system, message: _openai_compatible("https://api.mistral.ai/v1", mistral_key, mistral_model, system, message)},
        "cloudflare": {"key": cloudflare_key if cloudflare_account else "", "model": os.getenv("CLOUDFLARE_AI_MODEL", "@cf/meta/llama-3.1-8b-instruct"),
            "call": lambda system, message: _cloudflare(cloudflare_key, cloudflare_account, os.getenv("CLOUDFLARE_AI_MODEL", "@cf/meta/llama-3.1-8b-instruct"), system, message)},
        "cohere": {"key": cohere_key if _enabled("JARVIS_ENABLE_COHERE_FREE_TIER") else "", "model": os.getenv("COHERE_MODEL", "command-r7b-12-2024"),
            "call": lambda system, message: _cohere(cohere_key, os.getenv("COHERE_MODEL", "command-r7b-12-2024"), system, message)},
        "openai": {"key": os.getenv("OPENAI_API_KEY", ""), "model": os.getenv("OPENAI_MODEL", "gpt-4.1"),
            "call": lambda system, message: _openai_compatible(os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"), os.getenv("OPENAI_API_KEY", ""), os.getenv("OPENAI_MODEL", "gpt-4.1"), system, message)},
        "claude": {"key": os.getenv("ANTHROPIC_API_KEY", ""), "model": os.getenv("CLAUDE_MODEL", "claude-sonnet-4-5"),
            "call": lambda system, message: _anthropic(os.getenv("ANTHROPIC_API_KEY", ""), os.getenv("CLAUDE_MODEL", "claude-sonnet-4-5"), system, message)},
        "deepseek": {"key": os.getenv("DEEPSEEK_API_KEY", ""), "model": os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
            "call": lambda system, message: _openai_compatible(os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"), os.getenv("DEEPSEEK_API_KEY", ""), os.getenv("DEEPSEEK_MODEL", "deepseek-chat"), system, message)},
    }
    if free_only:
        # Local inference is opt-in: on a cloud host, loopback is not the user's PC.
        # Include only local Ollama when explicitly enabled, plus configured hosted free-tier options.
        names = ("gemini", "groq", "openrouter", "mistral", "cloudflare", "cohere")
        selected = {name: providers[name] for name in names if providers[name]["key"]}
        if _enabled("JARVIS_OLLAMA_ENABLED"):
            selected = {"ollama": providers["ollama"], **selected}
        return selected
    configured = {name: item for name, item in providers.items()
                  if name != "ollama" and item["key"]}
    if _enabled("JARVIS_OLLAMA_ENABLED"):
        configured["ollama"] = providers["ollama"]
    return configured

def _preferred_order(message: str) -> list[str]:
    free_only = _enabled("JARVIS_AI_FREE_ONLY")
    all_free = ["ollama", "gemini", "groq", "openrouter", "mistral", "cloudflare", "cohere"]
    all_providers = ["ollama", "gemini", "groq", "openrouter", "mistral", "cloudflare", "cohere", "claude", "openai", "deepseek"]
    forced = os.getenv("JARVIS_AI_PREFERRED_PROVIDER", "").strip().lower()
    if free_only:
        return all_free
    if forced in all_providers:
        return [forced] + [p for p in all_providers if p != forced]
    if re.search(r"(?i)\b(refactor|codebase|pull request|multi.?file|debug|programming|implement|repository|github|coding|bug)\b", message):
        preferred = ["claude", "ollama", "gemini", "groq", "openrouter", "mistral", "openai", "deepseek"]
    elif re.search(r"(?i)\b(cheap|low.?cost|routine|summari[sz]e|classify|extract|simple task)\b", message):
        preferred = ["ollama", "gemini", "groq", "openrouter", "mistral", "deepseek", "openai", "claude"]
    else:
        preferred = all_providers
    return preferred

def route_chat(message: str, system_prompt: str) -> tuple[str | None, str | None, str | None]:
    """Return (answer, error_code, provider_name), trying configured providers in order."""
    configured = _configured_providers()
    if not configured:
        return None, "HYBRID_AI_NOT_CONFIGURED", None
    errors = []
    for name in _preferred_order(message):
        provider = configured.get(name)
        if not provider:
            continue
        try:
            answer = provider["call"](system_prompt, message)
            if isinstance(answer, str) and answer.strip():
                return answer.strip(), None, name
            errors.append(name + ":EMPTY_RESPONSE")
        except (HTTPError, URLError, TimeoutError, OSError, ValueError, KeyError, IndexError, TypeError) as exc:
            # Do not return raw exception text; it may contain endpoint or account details.
            errors.append(name + ":" + type(exc).__name__)
    return None, "HYBRID_ALL_PROVIDERS_FAILED:" + ",".join(errors), None
