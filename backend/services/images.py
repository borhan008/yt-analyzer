"""Image generation with fallback across free providers.

Order: the user's image keys (by priority) -> keyless Pollinations as the last resort.

Watermarks: Cloudflare Workers AI and Hugging Face return clean images. Pollinations adds a small
"pollinations.ai" logo for anonymous use; with a (free) Pollinations token we pass the provider's
own `nologo=true` option. Keyless images are flagged `has_logo=True` so the UI can say so.
We never remove watermarks ourselves.
"""
import base64
import random
from urllib.parse import quote

import httpx

from ..config import HTTP_TIMEOUT
from .errors import AllProvidersFailed, ProviderError, error_from_response

IMAGE_TIMEOUT = max(HTTP_TIMEOUT, 50)


def _data_url(content: bytes, content_type: str = "image/jpeg") -> str:
    return f"data:{content_type};base64,{base64.b64encode(content).decode()}"


def _post(url: str, **kw) -> httpx.Response:
    try:
        resp = httpx.post(url, timeout=IMAGE_TIMEOUT, **kw)
    except httpx.HTTPError as exc:
        raise ProviderError("temporary", f"network: {exc.__class__.__name__}") from exc
    if resp.status_code != 200:
        raise error_from_response(resp)
    return resp


def pollinations_url(prompt: str, width: int, height: int, seed: int, nologo: bool = False) -> str:
    url = (f"https://image.pollinations.ai/prompt/{quote(prompt[:900])}"
           f"?width={width}&height={height}&seed={seed}&model=flux")
    return url + "&nologo=true" if nologo else url


def generate_with_key(provider: str, key: str, prompt: str, width: int = 1280, height: int = 720) -> dict:
    """Returns {"src", "has_logo"}. Raises ProviderError."""
    if provider == "cloudflare":
        if ":" not in key:
            raise ProviderError("invalid", "Cloudflare key must be ACCOUNT_ID:API_TOKEN")
        account, token = key.split(":", 1)
        resp = _post(f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/@cf/black-forest-labs/flux-1-schnell",
                     headers={"Authorization": f"Bearer {token}"}, json={"prompt": prompt[:2000], "steps": 6})
        try:
            b64 = resp.json()["result"]["image"]
        except (KeyError, ValueError) as exc:
            raise ProviderError("temporary", "unexpected Cloudflare response") from exc
        return {"src": f"data:image/jpeg;base64,{b64}", "has_logo": False}

    if provider == "huggingface":
        resp = _post("https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell",
                     headers={"Authorization": f"Bearer {key}", "Accept": "image/jpeg"},
                     json={"inputs": prompt[:2000], "parameters": {"width": width, "height": height}})
        ctype = resp.headers.get("content-type", "image/jpeg").split(";")[0]
        if not ctype.startswith("image/"):
            raise ProviderError("temporary", "Hugging Face did not return an image")
        return {"src": _data_url(resp.content, ctype), "has_logo": False}

    if provider == "pollinations":
        url = pollinations_url(prompt, width, height, random.randint(1, 10**9), nologo=True)
        try:
            resp = httpx.get(url, headers={"Authorization": f"Bearer {key}"}, timeout=IMAGE_TIMEOUT,
                             follow_redirects=True)
        except httpx.HTTPError as exc:
            raise ProviderError("temporary", f"network: {exc.__class__.__name__}") from exc
        if resp.status_code != 200:
            raise error_from_response(resp)
        return {"src": _data_url(resp.content, resp.headers.get("content-type", "image/jpeg").split(";")[0]),
                "has_logo": False}

    raise ProviderError("bad_request", f"unknown image provider {provider}")


def keyless(prompt: str, width: int = 1280, height: int = 720) -> dict:
    """Anonymous Pollinations: the browser loads the URL directly. Carries a small pollinations.ai logo."""
    return {"src": pollinations_url(prompt, width, height, random.randint(1, 10**9)), "has_logo": True}


def generate(db, user, prompt: str, width: int = 1280, height: int = 720) -> dict:
    """Try the user's image keys with fallback, then keyless Pollinations. Returns {"src","has_logo","provider"}."""
    from .router import run_with_fallback  # local import avoids a cycle

    try:
        result, key = run_with_fallback(db, user, "image",
                                        lambda p, k: generate_with_key(p, k, prompt, width, height))
        return {**result, "provider": key.provider}
    except AllProvidersFailed:
        return {**keyless(prompt, width, height), "provider": "pollinations (free, with logo)"}


def test_key(provider: str, key: str) -> None:
    """Cheap check that an image key works."""
    if provider == "huggingface":
        try:
            resp = httpx.get("https://huggingface.co/api/whoami-v2", headers={"Authorization": f"Bearer {key}"},
                             timeout=HTTP_TIMEOUT)
        except httpx.HTTPError as exc:
            raise ProviderError("temporary", f"network: {exc.__class__.__name__}") from exc
        if resp.status_code != 200:
            raise error_from_response(resp)
        return
    # Cloudflare / Pollinations: generate one tiny image
    generate_with_key(provider, key, "a small red circle on white", 256, 256)
