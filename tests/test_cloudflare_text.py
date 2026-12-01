"""Cloudflare Workers AI as an AI text provider (no network: httpx is faked)."""
import httpx
import pytest

from backend.services import providers
from backend.services.errors import ProviderError


class FakeResp:
    def __init__(self, status, data):
        self.status_code, self._data, self.text, self.headers = status, data, str(data), {}

    def json(self):
        return self._data


def test_generate_text_uses_native_endpoint(monkeypatch):
    seen = {}

    def fake_post(url, json, headers, timeout):
        seen.update(url=url, auth=headers["Authorization"], body=json)
        return FakeResp(200, {"result": {"response": '{"ok": true}'}, "success": True})

    monkeypatch.setattr(httpx, "post", fake_post)
    out = providers.generate_text("cloudflare_ai", "acc123:tok456", "hi", json_mode=True)
    assert out == '{"ok": true}'
    assert seen["url"] == "https://api.cloudflare.com/client/v4/accounts/acc123/ai/run/@cf/meta/llama-3.3-70b-instruct-fp8-fast"
    assert seen["auth"] == "Bearer tok456"  # only the token is sent, not the account id
    assert seen["body"]["messages"][1]["content"] == "hi"


def test_custom_model_is_used(monkeypatch):
    seen = {}
    monkeypatch.setattr(httpx, "post", lambda url, json, headers, timeout:
                        seen.update(url=url) or FakeResp(200, {"result": {"response": "x"}}))
    providers.generate_text("cloudflare_ai", "a:b", "hi", model="@cf/qwen/qwen2.5-coder-32b-instruct")
    assert seen["url"].endswith("/ai/run/@cf/qwen/qwen2.5-coder-32b-instruct")


def test_falls_back_to_openai_compatible_endpoint(monkeypatch):
    urls = []

    def fake_post(url, json, headers, timeout):
        urls.append(url)
        if "/ai/run/" in url:
            return FakeResp(400, {"errors": [{"code": 5007, "message": "No such model"}]})
        return FakeResp(200, {"choices": [{"message": {"content": "hello"}}]})

    monkeypatch.setattr(httpx, "post", fake_post)
    assert providers.generate_text("cloudflare_ai", "a:b", "hi") == "hello"
    assert urls[1].endswith("/ai/v1/chat/completions")


def test_rejected_key_keeps_cloudflare_message(monkeypatch):
    monkeypatch.setattr(httpx, "post", lambda url, json, headers, timeout:
                        FakeResp(403, {"errors": [{"code": 10000, "message": "Authentication error"}]}))
    with pytest.raises(ProviderError) as e:
        providers.generate_text("cloudflare_ai", "a:b", "hi")
    assert e.value.kind == "invalid" and "Authentication error (code 10000)" in e.value.message


def test_bad_key_format_is_invalid():
    with pytest.raises(ProviderError) as e:
        providers.generate_text("cloudflare_ai", "no-colon-here", "hi")
    assert e.value.kind == "invalid"


def test_list_models(monkeypatch):
    def fake_get(url, params, headers, timeout):
        assert url.endswith("/accounts/acc/ai/models/search") and params["task"] == "Text Generation"
        return FakeResp(200, {"result": [{"name": "@cf/meta/llama-3.1-8b-instruct"}, {"name": "@cf/meta/llama-3.3-70b-instruct-fp8-fast"}]})

    monkeypatch.setattr(httpx, "get", fake_get)
    assert providers.list_models("cloudflare_ai", "acc:tok") == ["@cf/meta/llama-3.1-8b-instruct", "@cf/meta/llama-3.3-70b-instruct-fp8-fast"]


def test_add_cloudflare_text_key(auth_client):
    assert auth_client.post("/api/keys", json={"provider": "cloudflare_ai", "key": "tokenonly"}).status_code == 400
    k = auth_client.post("/api/keys", json={"provider": "cloudflare_ai", "key": "acc123:tok456FAKE",
                                            "models": ["@cf/meta/llama-3.1-8b-instruct"]}).json()
    assert k["category"] == "text" and k["models"] == ["@cf/meta/llama-3.1-8b-instruct"]
    assert k["default_model"].startswith("@cf/")
    assert any(p["id"] == "cloudflare_ai" for p in auth_client.get("/api/keys/providers").json())


# --- Explaining a rejected Cloudflare key --------------------------------------------------

ACC = "0123456789abcdef0123456789abcdef"


def test_diagnose_bad_account_id():
    assert "Account ID doesn't look right" in providers.diagnose_cloudflare("my-account:tok")


def test_diagnose_swapped_fields():
    assert "swapped" in providers.diagnose_cloudflare(f"sometoken_ABC:{ACC}")


def fake_cloudflare(active: bool, accounts: list | None, monkeypatch=None):
    if monkeypatch:  # the diagnosis also makes one tiny Workers AI call
        monkeypatch.setattr(httpx, "post", lambda url, json, headers, timeout:
                            FakeResp(403, {"errors": [{"code": 10000, "message": "Authentication error"}]}))

    def get(url, headers, timeout, params=None):
        if url.endswith("/tokens/verify"):
            return FakeResp(200, {"result": {"status": "active"}}) if active else FakeResp(401, {"success": False})
        return FakeResp(200, {"result": accounts}) if accounts is not None else FakeResp(403, {"success": False})
    return get


@pytest.mark.parametrize("active, accounts, expected", [
    (False, None, "doesn't accept this token"),
    (True, [], "isn't linked to any account"),
    (True, [{"id": "ffffffffffffffffffffffffffffffff", "name": "Borhan"}], "may be a Zone ID"),
    (True, [{"id": ACC, "name": "Borhan"}], "no Workers AI permission"),
    (True, None, "Account Resources"),
])
def test_diagnose_token(monkeypatch, active, accounts, expected):
    monkeypatch.setattr(httpx, "get", fake_cloudflare(active, accounts, monkeypatch))
    msg = providers.diagnose_cloudflare(f"{ACC}:tok")
    assert expected in msg
    if active:
        assert "Authentication error (code 10000)" in msg  # Cloudflare's own words are shown
    if accounts and accounts[0]["id"] != ACC:
        assert accounts[0]["id"] in msg  # tells the user the right Account ID


def test_key_test_shows_diagnosis(auth_client, monkeypatch):
    from backend.routers import keys as keys_router
    k = auth_client.post("/api/keys", json={"provider": "cloudflare_ai", "key": f"{ACC}:tokFAKE"}).json()

    def rejected(*a, **kw):
        raise ProviderError("invalid", "HTTP 403: key rejected")

    monkeypatch.setattr(keys_router, "generate_text", rejected)
    monkeypatch.setattr(httpx, "get", fake_cloudflare(True, [{"id": ACC, "name": "Me"}], monkeypatch))
    r = auth_client.post(f"/api/keys/{k['id']}/test").json()
    assert r["ok"] is False and "no Workers AI permission" in r["error"]


def test_providers_list_two_fields_for_cloudflare(auth_client):
    p = {x["id"]: x for x in auth_client.get("/api/keys/providers").json()}
    assert [f["name"] for f in p["cloudflare_ai"]["fields"]] == ["account_id", "token"]
    assert "fields" not in p["groq"]


def test_both_endpoints_fail_reports_main_error(monkeypatch):
    def fake_post(url, json, headers, timeout):
        if "/ai/run/" in url:
            return FakeResp(400, {"errors": [{"code": 5006, "message": "max_tokens too large"}]})
        return FakeResp(403, {"errors": [{"code": 10000, "message": "Authentication error"}]})

    monkeypatch.setattr(httpx, "post", fake_post)
    with pytest.raises(ProviderError) as e:
        providers.generate_text("cloudflare_ai", "a:b", "hi")
    assert e.value.kind == "bad_request"  # not "invalid": the key reached the main endpoint fine
    assert "max_tokens too large" in e.value.message and "fallback endpoint" in e.value.message


def test_model_failure_with_working_token_is_not_invalid(auth_client, monkeypatch):
    from backend.routers import keys as keys_router
    k = auth_client.post("/api/keys", json={"provider": "cloudflare_ai", "key": f"{ACC}:tokFAKE"}).json()

    def rejected(*a, **kw):
        raise ProviderError("invalid", "HTTP 403: key rejected (Forbidden model)")

    monkeypatch.setattr(keys_router, "generate_text", rejected)
    monkeypatch.setattr(httpx, "post", lambda url, json, headers, timeout: FakeResp(200, {"result": {"response": "ok"}}))
    monkeypatch.setattr(httpx, "get", lambda url, headers, timeout, params=None: FakeResp(200, {"result": {"status": "active"}}))
    r = auth_client.post(f"/api/keys/{k['id']}/test").json()
    assert r["ok"] is False
    assert r["models"][0]["error"].startswith("bad_request: HTTP 403: key rejected (Forbidden model)")
    assert "this model is the problem" in r["models"][0]["error"]
    assert r["key"]["status"] != "invalid"
