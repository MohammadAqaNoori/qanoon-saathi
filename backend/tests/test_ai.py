"""The AI seam: off by default, grounded when on, and any failure falls back to the rules-based answer."""
import httpx

from app.ai import provider as P
from app.ai.provider import AINotEnabled, AIUnavailable, AnthropicProvider, NoAIProvider, Passage
from app.config import get_settings
from tests.conftest import auth_header, make_user

PASSAGE = Passage("s1", "CrPC section 497", "Bail", "When bail may be taken in non-bailable offences.")


class FakeResp:
    def __init__(self, text="Bail may be granted in some cases [1]."):
        self.text = text

    def raise_for_status(self): ...

    def json(self):
        return {"content": [{"type": "text", "text": self.text}]}


def test_off_by_default():
    assert isinstance(P.get_provider(), NoAIProvider)


def test_enabled_needs_flag_and_key(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "ai_enabled", True)
    monkeypatch.setattr(s, "anthropic_api_key", "")
    assert isinstance(P.get_provider(), NoAIProvider)
    monkeypatch.setattr(s, "anthropic_api_key", "k")
    assert isinstance(P.get_provider(), AnthropicProvider)


def test_answer_is_grounded_and_disclaimed(monkeypatch):
    seen = {}

    def fake_post(url, **kw):
        seen.update(kw["json"])
        return FakeResp()

    monkeypatch.setattr(httpx, "post", fake_post)
    ans = AnthropicProvider("k", "m").answer("what is bail", [PASSAGE], "en")
    assert "not legal advice" in ans.text and ans.citations[0]["id"] == "s1"
    assert "ONLY the numbered passages" in seen["system"] and "<passages>" in seen["messages"][0]["content"]


def test_no_passages_never_calls_model(monkeypatch):
    monkeypatch.setattr(httpx, "post", lambda *a, **k: (_ for _ in ()).throw(AssertionError("called")))
    try:
        AnthropicProvider("k", "m").answer("x", [], "en")
        assert False
    except AIUnavailable:
        pass


def test_failure_is_an_ainotenabled_and_hides_details(monkeypatch):
    def boom(*a, **k):
        raise httpx.ConnectError("secret-key-in-url")

    monkeypatch.setattr(httpx, "post", boom)
    try:
        AnthropicProvider("k", "m").draft_clause("late fee")
        assert False
    except AINotEnabled as e:
        assert "secret" not in str(e)


def test_chat_falls_back_when_ai_fails(client, monkeypatch):
    class Broken(AnthropicProvider):
        def _call(self, *a, **k):
            raise AIUnavailable("down")

    monkeypatch.setattr("app.routers.chat.get_provider", lambda: Broken("k", "m"))
    make_user(client, "ai@t.pk")
    h = auth_header(client, "ai@t.pk")
    cid = client.post("/api/chats", headers=h).json()["id"]
    r = client.post(f"/api/chats/{cid}/messages", json={"content": "what is section 497"}, headers=h)
    assert r.status_code == 200 and "event: done" in r.text


def test_emergency_never_reaches_model(client, monkeypatch):
    monkeypatch.setattr("app.routers.chat.get_provider", lambda: (_ for _ in ()).throw(AssertionError("model called")))
    make_user(client, "ai2@t.pk")
    h = auth_header(client, "ai2@t.pk")
    cid = client.post("/api/chats", headers=h).json()["id"]
    r = client.post(f"/api/chats/{cid}/messages", json={"content": "my husband is beating me"}, headers=h)
    assert r.status_code == 200
