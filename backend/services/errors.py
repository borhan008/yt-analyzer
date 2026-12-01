"""Errors that tell the fallback router what went wrong with a key."""
import httpx


class ProviderError(Exception):
    """kind is one of:
    rate_limit  - too many requests right now, try again soon
    quota       - daily/monthly quota used up
    invalid     - key is wrong, revoked or lacks permission
    temporary   - provider is down / timed out
    bad_request - our request was rejected (not the key's fault)
    """

    def __init__(self, kind: str, message: str):
        super().__init__(message)
        self.kind = kind
        self.message = message[:300]


class AllProvidersFailed(Exception):
    def __init__(self, category: str, attempts: list[dict]):
        self.category = category
        self.attempts = attempts
        if not attempts:
            msg = f"No usable {category} API key. Add one on the API Keys page."
        else:
            msg = f"All {category} keys failed: " + "; ".join(
                f"{a['provider']}#{a['key_id']}: {a['error']}" for a in attempts
            )
        super().__init__(msg)


QUOTA_WORDS = ("quota", "exceeded your current", "resource_exhausted", "dailylimit", "billing")


def provider_message(resp: httpx.Response) -> str:
    """The provider's own error text, if the body has one (Cloudflare, OpenAI-style and Google shapes)."""
    try:
        data = resp.json()
    except ValueError:
        return ""
    if not isinstance(data, dict):
        return ""
    errs = data.get("errors")
    if isinstance(errs, list) and errs and isinstance(errs[0], dict):  # Cloudflare
        e = errs[0]
        return f"{e.get('message', '')} (code {e['code']})" if e.get("code") else str(e.get("message", ""))
    err = data.get("error")
    if isinstance(err, dict):
        return str(err.get("message", ""))
    if isinstance(err, str):
        return err
    return ""


def error_from_response(resp: httpx.Response) -> ProviderError:
    """Map an HTTP error response from any provider to a ProviderError."""
    status = resp.status_code
    text = resp.text[:500]
    low = text.lower()
    if status == 429:
        kind = "quota" if any(w in low for w in ("per day", "daily", "quota exceeded", "insufficient_quota")) else "rate_limit"
        return ProviderError(kind, f"HTTP 429: {text[:150]}")
    if status == 403 and any(w in low for w in QUOTA_WORDS):
        return ProviderError("quota", f"HTTP 403 quota: {text[:150]}")
    if status in (401, 403):
        said = provider_message(resp)[:160]
        return ProviderError("invalid", f"HTTP {status}: key rejected" + (f" ({said})" if said else ""))
    if status == 400 and ("api key not valid" in low or "api_key_invalid" in low or "invalid api key" in low):
        return ProviderError("invalid", "HTTP 400: API key not valid")
    if status == 402:
        return ProviderError("quota", "HTTP 402: payment required / out of credits")
    if status >= 500:
        return ProviderError("temporary", f"HTTP {status}: provider error")
    return ProviderError("bad_request", f"HTTP {status}: {text[:150]}")
