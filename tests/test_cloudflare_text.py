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


def test_generate_text_calls_openai_compatible_endpoint(monkeypatch):
    seen = {}

    def fake_post(url, json, headers, timeout):
        seen.update(url=url, model=json["model"], auth=headers["Authorization"], fmt=json.get("response_format"))
        return FakeResp(200, {"choices": [{"message": {"content": '{"ok": true}'}}]})

    monkeypatch.setattr(httpx, "post", fake_post)
    out = providers.generate_text("cloudflare_ai", "acc123:tok456", "hi", json_mode=True)
    assert out == '{"ok": true}'
    assert seen["url"] == "https://api.cloudflare.com/client/v4/accounts/acc123/ai/v1/chat/completions"
    assert seen["auth"] == "Bearer tok456"  # only the token is sent, not the account id
    assert seen["model"] == "@cf/meta/llama-3.3-70b-instruct-fp8-fast"
    assert seen["fmt"] is None  # JSON is requested in the prompt, not via response_format


def test_custom_model_is_used(monkeypatch):
    seen = {}
    monkeypatch.setattr(httpx, "post", lambda url, json, headers, timeout:
                        seen.update(model=json["model"]) or FakeResp(200, {"choices": [{"message": {"content": "x"}}]}))
    providers.generate_text("cloudflare_ai", "a:b", "hi", model="@cf/qwen/qwen2.5-coder-32b-instruct")
    assert seen["model"] == "@cf/qwen/qwen2.5-coder-32b-instruct"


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
