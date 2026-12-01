"""Supported providers and their text-generation calls."""
import re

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
    "cloudflare_ai": {
        "label": "Cloudflare Workers AI (Llama, text)",
        "category": "text",
        "docs": "https://developers.cloudflare.com/workers-ai/get-started/rest-api/",
        "hint": "Free daily allowance (10,000 neurons/day). The token needs Workers AI permission.",
    },
    "cloudflare": {
        "label": "Cloudflare Workers AI (FLUX, images)",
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

# Keys entered as two fields (Account ID + API token) and stored as "ACCOUNT_ID:API_TOKEN".
CLOUDFLARE_PROVIDERS = ("cloudflare", "cloudflare_ai")
ACCOUNT_TOKEN_FIELDS = [
    {"name": "account_id", "label": "Account ID", "secret": False,
     "placeholder": "32-character ID, e.g. 0123456789abcdef0123456789abcdef",
     "help": "Cloudflare dashboard → Workers AI → Use REST API (or your account's overview page)."},
    {"name": "token", "label": "API token", "secret": True, "placeholder": "Workers AI API token",
     "help": "Create it with the 'Workers AI' template. Not the Global API Key."},
]
for _p in CLOUDFLARE_PROVIDERS:
    PROVIDERS[_p]["fields"] = ACCOUNT_TOKEN_FIELDS
    PROVIDERS[_p]["hint"] = PROVIDERS[_p]["hint"].replace(" Paste as ACCOUNT_ID:API_TOKEN;", "").replace(" Paste as ACCOUNT_ID:API_TOKEN.", "")

CATEGORIES = {
    "youtube": ["youtube"],
    "text": ["gemini", "groq", "openrouter", "cloudflare_ai", "openai"],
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


CLOUDFLARE_API = "https://api.cloudflare.com/client/v4/accounts"


def split_cloudflare_key(key: str) -> tuple[str, str]:
    """Cloudflare keys are stored as ACCOUNT_ID:API_TOKEN."""
    account, _, token = key.strip().partition(":")
    if not account or not token:
        raise ProviderError("invalid", "Cloudflare key must be ACCOUNT_ID:API_TOKEN")
    return account.strip(), token.strip()


HEX32 = re.compile(r"^[0-9a-f]{32}$")


def diagnose_cloudflare(key: str) -> str:
    """Explain *why* Cloudflare rejected a key, in words the user can act on."""
    account, _, token = key.strip().partition(":")
    account, token = account.strip(), token.strip()
    if not account or not token:
        return "Enter both the Account ID and the API token."
    if not HEX32.match(account.lower()):
        if HEX32.match(token.lower()):
            return "The Account ID and API token look swapped. The Account ID is the 32-character code (0-9, a-f)."
        return ("The Account ID doesn't look right: it should be 32 characters (0-9, a-f). Find it in the Cloudflare "
                "dashboard → Workers AI → Use REST API, or on your account's overview page.")
    try:
        user = httpx.get("https://api.cloudflare.com/client/v4/user/tokens/verify",
                         headers={"Authorization": f"Bearer {token}"}, timeout=HTTP_TIMEOUT)
        acct = httpx.get(f"{CLOUDFLARE_API}/{account}/tokens/verify",
                         headers={"Authorization": f"Bearer {token}"}, timeout=HTTP_TIMEOUT)
    except httpx.HTTPError:
        return "Cloudflare rejected the key (couldn't check why: network error)."

    def active(resp) -> bool:
        try:
            return resp.status_code == 200 and resp.json().get("result", {}).get("status") == "active"
        except ValueError:
            return False

    if not active(user) and not active(acct):
        return ("Cloudflare doesn't accept this token. Use an API token, not the Global API Key: Cloudflare dashboard → "
                "Workers AI → Use REST API → Create a Workers AI API Token, then paste that token.")
    # Which accounts can this token see? Compare with the Account ID the user typed.
    try:
        listed = httpx.get(f"{CLOUDFLARE_API}", params={"per_page": 50},
                           headers={"Authorization": f"Bearer {token}"}, timeout=HTTP_TIMEOUT)
        accounts = [(a.get("id", ""), a.get("name", "")) for a in listed.json().get("result") or []]             if listed.status_code == 200 else []
    except (httpx.HTTPError, ValueError, AttributeError):
        accounts = []
    if accounts and account.lower() not in {a.lower() for a, _ in accounts}:
        options = ", ".join(f"{name or 'account'} ({aid})" for aid, name in accounts[:3])
        return (f"The Account ID you entered isn't an account this token belongs to (it may be a Zone ID). "
                f"This token works with: {options}. Paste that Account ID instead.")
    if accounts:
        return ("The Account ID is right and the token is valid, but the token has no Workers AI permission. In Cloudflare → "
                "My Profile → API Tokens, edit the token and add Account → Workers AI → Read (and Edit), or create a "
                "new token from the 'Workers AI' template.")
    return ("The token is valid, but it has no Workers AI access for this Account ID. Make sure you copied the Account ID "
            "(not the Zone ID) from the same Cloudflare account, and that the token has the Workers AI permission "
            "(the 'Workers AI' token template sets this up).")


def _cloudflare_text(key: str, prompt: str, system: str, model: str) -> str:
    account, token = split_cloudflare_key(key)
    # Workers AI's OpenAI-compatible endpoint. JSON mode isn't supported by every model,
    # so (like OpenRouter) we ask for JSON in the prompt and parse/repair it ourselves.
    return _openai_compatible(f"{CLOUDFLARE_API}/{account}/ai/v1/chat/completions", token,
                              model, prompt, system, False)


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
    if provider == "cloudflare_ai":
        return _cloudflare_text(key, prompt, system, model)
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
        elif provider == "cloudflare_ai":
            account, token = split_cloudflare_key(key)
            resp = httpx.get(f"{CLOUDFLARE_API}/{account}/ai/models/search",
                             params={"task": "Text Generation", "per_page": 200},
                             headers={"Authorization": f"Bearer {token}"}, timeout=HTTP_TIMEOUT)
        else:
            return []
    except httpx.HTTPError as exc:
        raise ProviderError("temporary", f"network: {exc.__class__.__name__}") from exc
    if resp.status_code != 200:
        raise error_from_response(resp)
    data = resp.json()
    if provider == "cloudflare_ai":
        ids = [m["name"] for m in data.get("result", []) if m.get("name")]
    elif provider == "gemini":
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
