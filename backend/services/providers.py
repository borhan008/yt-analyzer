"""Supported providers and their text-generation calls."""
import httpx

from ..config import HTTP_TIMEOUT, MODELS
from .errors import ProviderError, error_from_response

# category -> providers in that category
PROVIDERS = {
    "youtube": {
        "label": "YouTube Data API v3",
        "category": "youtube",
        "docs": "https://console.cloud.google.com/apis/library/youtube.googleapis.com",
        "hint": "Free: 10,000 units/day per Google Cloud project.",
    },
    "gemini": {
        "label": "Google Gemini",
        "category": "text",
        "docs": "https://aistudio.google.com/apikey",
        "hint": "Free tier available in Google AI Studio.",
    },
    "groq": {
        "label": "Groq (Llama)",
        "category": "text",
        "docs": "https://console.groq.com/keys",
        "hint": "Very fast, generous free tier.",
    },
    "openrouter": {
        "label": "OpenRouter",
        "category": "text",
        "docs": "https://openrouter.ai/keys",
        "hint": "Many free ':free' models behind one key.",
    },
    "openai": {
        "label": "OpenAI",
        "category": "text",
        "docs": "https://platform.openai.com/api-keys",
        "hint": "Paid; used only if you add it.",
    },
    "cloudflare": {
        "label": "Cloudflare Workers AI (FLUX)",
        "category": "image",
        "docs": "https://developers.cloudflare.com/workers-ai/get-started/rest-api/",
        "hint": "Free daily allowance, no watermark. Paste as ACCOUNT_ID:API_TOKEN.",
    },
    "huggingface": {
        "label": "Hugging Face (FLUX)",
        "category": "image",
        "docs": "https://huggingface.co/settings/tokens",
        "hint": "Free monthly credits, no watermark. Token needs 'Inference Providers' permission.",
    },
    "pollinations": {
        "label": "Pollinations",
        "category": "image",
        "docs": "https://auth.pollinations.ai",
        "hint": "Free token removes the pollinations.ai logo. Without any image key, images still work but carry the logo.",
    },
}

CATEGORIES = {
    "youtube": ["youtube"],
    "text": ["gemini", "groq", "openrouter", "openai"],
    "image": ["cloudflare", "huggingface", "pollinations"],
}


def _openai_compatible(url: str, key: str, model: str, prompt: str, system: str, json_mode: bool,
                       extra_headers: dict | None = None) -> str:
    body = {
        "model": model,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        "temperature": 0.7,
    }
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    headers = {"Authorization": f"Bearer {key}", **(extra_headers or {})}
    try:
        resp = httpx.post(url, json=body, headers=headers, timeout=HTTP_TIMEOUT)
    except httpx.HTTPError as exc:
        raise ProviderError("temporary", f"network: {exc.__class__.__name__}") from exc
    if resp.status_code != 200:
        raise error_from_response(resp)
    try:
        return resp.json()["choices"][0]["message"]["content"] or ""
    except (KeyError, IndexError, ValueError) as exc:
        raise ProviderError("temporary", "unexpected response shape") from exc


def _gemini(key: str, prompt: str, system: str, json_mode: bool, model: str) -> str:
    model = model.removeprefix("models/")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body: dict = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.7},
    }
    if json_mode:
        body["generationConfig"]["responseMimeType"] = "application/json"
    try:
        resp = httpx.post(url, json=body, headers={"x-goog-api-key": key}, timeout=HTTP_TIMEOUT)
    except httpx.HTTPError as exc:
        raise ProviderError("temporary", f"network: {exc.__class__.__name__}") from exc
    if resp.status_code != 200:
        raise error_from_response(resp)
    try:
        parts = resp.json()["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts)
    except (KeyError, IndexError, ValueError) as exc:
        raise ProviderError("temporary", "empty or blocked response") from exc


def default_model(provider: str) -> str | None:
    return MODELS.get(provider)


def generate_text(provider: str, key: str, prompt: str,
                  system: str = "You are a helpful YouTube growth strategist.", json_mode: bool = False,
                  model: str | None = None) -> str:
    """Call one provider with one key (and optionally a specific model). Raises ProviderError."""
    model = (model or "").strip() or default_model(provider) or ""
    if provider == "gemini":
        return _gemini(key, prompt, system, json_mode, model)
    if provider == "groq":
        return _openai_compatible("https://api.groq.com/openai/v1/chat/completions", key,
                                  model, prompt, system, json_mode)
    if provider == "openrouter":
        # OpenRouter's free models don't all support JSON mode, so we ask for JSON in the prompt instead.
        return _openai_compatible("https://openrouter.ai/api/v1/chat/completions", key,
                                  model, prompt, system, False, {"X-Title": "yt-analyzer"})
    if provider == "openai":
        return _openai_compatible("https://api.openai.com/v1/chat/completions", key,
                                  model, prompt, system, json_mode)
    raise ProviderError("bad_request", f"unknown text provider {provider}")


def list_models(provider: str, key: str) -> list[str]:
    """Models this key can use for chat/text generation (best effort, sorted)."""
    try:
        if provider == "gemini":
            resp = httpx.get("https://generativelanguage.googleapis.com/v1beta/models",
                             params={"pageSize": 200}, headers={"x-goog-api-key": key}, timeout=HTTP_TIMEOUT)
        elif provider == "groq":
            resp = httpx.get("https://api.groq.com/openai/v1/models",
                             headers={"Authorization": f"Bearer {key}"}, timeout=HTTP_TIMEOUT)
        elif provider == "openrouter":
            resp = httpx.get("https://openrouter.ai/api/v1/models", timeout=HTTP_TIMEOUT)
        elif provider == "openai":
            resp = httpx.get("https://api.openai.com/v1/models",
                             headers={"Authorization": f"Bearer {key}"}, timeout=HTTP_TIMEOUT)
        else:
            return []
    except httpx.HTTPError as exc:
        raise ProviderError("temporary", f"network: {exc.__class__.__name__}") from exc
    if resp.status_code != 200:
        raise error_from_response(resp)
    data = resp.json()
    if provider == "gemini":
        ids = [m["name"].removeprefix("models/") for m in data.get("models", [])
               if "generateContent" in m.get("supportedGenerationMethods", [])
               and not any(x in m["name"] for x in ("embedding", "aqa", "imagen", "tts", "image"))]
    else:
        ids = [m["id"] for m in data.get("data", [])]
        if provider == "openrouter":
            ids = [i for i in ids if i.endswith(":free")]  # only free models
        if provider == "openai":
            ids = [i for i in ids if i.startswith(("gpt-", "o1", "o3", "o4"))]
        if provider == "groq":
            ids = [i for i in ids if not any(x in i for x in ("whisper", "tts", "guard", "playai", "orpheus", "prompt-guard"))]
    return sorted(set(ids))
