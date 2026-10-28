"""OpenAI Responses API adapter for JARVIS (stdlib only)."""
from __future__ import annotations
import json, os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
OPENAI_REASONING_EFFORT = os.getenv("OPENAI_REASONING_EFFORT", "medium").strip().lower()
def _bounded_timeout(value: str) -> int:
    """Parse deployment timeout safely and keep provider calls bounded."""
    try:
        seconds = int(value)
    except (TypeError, ValueError):
        return 45
    return max(5, min(90, seconds))


OPENAI_TIMEOUT_SECONDS = _bounded_timeout(os.getenv("OPENAI_TIMEOUT_SECONDS", "45"))
ALLOWED_REASONING_EFFORTS = {"none", "low", "medium", "high", "xhigh"}

def _extract_text_and_citations(data):
    texts, citations = [], []
    for item in data.get("output", []):
        if not isinstance(item, dict) or item.get("type") != "message":
            continue
        for block in item.get("content", []):
            if not isinstance(block, dict):
                continue
            if block.get("type") == "output_text":
                value = block.get("text", "")
                if isinstance(value, str) and value.strip():
                    texts.append(value.strip())
                for ann in block.get("annotations", []):
                    if isinstance(ann, dict) and ann.get("type") == "url_citation":
                        url = ann.get("url")
                        if isinstance(url, str) and url.startswith(("https://", "http://")):
                            citation = {"url": url, "title": str(ann.get("title", url))[:300]}
                            if citation not in citations:
                                citations.append(citation)
    if not texts and isinstance(data.get("output_text"), str) and data["output_text"].strip():
        texts.append(data["output_text"].strip())
    return "\n\n".join(texts), citations[:30]

def responses_chat(message, system_prompt, api_key, model, research=False):
    if not api_key:
        return None, "CLOUD_AI_NOT_CONFIGURED", []
    effort = OPENAI_REASONING_EFFORT
    if effort not in ALLOWED_REASONING_EFFORTS:
        return None, "INVALID_OPENAI_REASONING_EFFORT", []
    payload = {"model": model, "instructions": system_prompt, "input": message,
               "max_output_tokens": 2400 if research else 900}
    if effort != "none":
        payload["reasoning"] = {"effort": effort}
    if research:
        payload["tools"] = [{"type": "web_search"}]
        payload["tool_choice"] = "auto"
    req = Request(OPENAI_BASE_URL + "/responses", data=json.dumps(payload).encode(),
                  headers={"Content-Type": "application/json", "Authorization": "Bearer " + api_key},
                  method="POST")
    try:
        with urlopen(req, timeout=OPENAI_TIMEOUT_SECONDS) as response:
            raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            return None, "AI_PROVIDER_RESPONSE_TOO_LARGE", []
        data = json.loads(raw.decode("utf-8", "replace"))
        if not isinstance(data, dict):
            return None, "AI_PROVIDER_INVALID_RESPONSE", []
        answer, citations = _extract_text_and_citations(data)
        return (answer, None, citations) if answer else (None, "EMPTY_MODEL_RESPONSE", citations)
    except HTTPError as exc:
        return None, "AI_PROVIDER_HTTP_" + str(exc.code), []
    except (URLError, TimeoutError, OSError, json.JSONDecodeError, TypeError, AttributeError) as exc:
        return None, "AI_PROVIDER_ERROR_" + type(exc).__name__, []
