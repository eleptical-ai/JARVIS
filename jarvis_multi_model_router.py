"""Safe multi-provider AI routing for JARVIS (stdlib-only).

For a zero-API-fee setup, enable JARVIS_AI_FREE_ONLY=true and run Ollama on the same machine as the JARVIS gateway. Otherwise, optional provider keys can enable hosted providers. Credentials are never returned.
"""
from __future__ import annotations

import ipaddress
import json
import os
import re
from urllib.parse import urlsplit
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

def _enabled(name: str) -> bool:
    return os.getenv(name, "false").strip().lower() in ("1", "true", "yes", "on")


def _validated_freellmapi_base_url(base_url: str) -> str:
    """Require TLS for remote gateways; allow plaintext only to a literal loopback host."""
    try:
        parsed = urlsplit(base_url)
        hostname = parsed.hostname
        # Accessing .port also validates malformed port syntax.
        _ = parsed.port
        loopback = hostname == "localhost"
        if hostname and not loopback:
            try:
                loopback = ipaddress.ip_address(hostname).is_loopback
            except ValueError:
                loopback = False
    except ValueError as exc:
        raise ValueError("Invalid FreeLLMAPI gateway URL") from exc
    if (parsed.scheme not in ("http", "https") or not hostname
            or parsed.username is not None or parsed.password is not None
            or parsed.query or parsed.fragment):
        raise ValueError("Invalid FreeLLMAPI gateway URL")
    if parsed.scheme == "http" and not loopback:
        raise ValueError("Remote FreeLLMAPI gateways must use HTTPS")
    return base_url.rstrip("/")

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
    freellmapi_key = os.getenv("FREELLMAPI_API_KEY", "")
    freellmapi_base_url = os.getenv("FREELLMAPI_BASE_URL", "http://127.0.0.1:3001/v1").rstrip("/")
    freellmapi_model = os.getenv("FREELLMAPI_MODEL", "auto")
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
        "freellmapi": {"key": freellmapi_key, "model": freellmapi_model,
            "call": lambda system, message: _openai_compatible(_validated_freellmapi_base_url(freellmapi_base_url), freellmapi_key, freellmapi_model, system, message)},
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
        names = ("freellmapi", "gemini", "groq", "openrouter", "mistral")
        # FreeLLMAPI can route to custom or paid endpoints too. In strict free-only
        # mode it is eligible only after the operator confirms its own chain is free-only.
        freellmapi_free_confirmed = _enabled("JARVIS_FREELLMAPI_FREE_ONLY_CONFIRMED")
        selected = {name: providers[name] for name in names
                    if providers[name]["key"] and (name != "freellmapi" or freellmapi_free_confirmed)}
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
    all_free = ["ollama", "freellmapi", "gemini", "groq", "openrouter", "mistral"]
    all_providers = ["ollama", "freellmapi", "gemini", "groq", "openrouter", "mistral", "claude", "openai", "deepseek"]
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
