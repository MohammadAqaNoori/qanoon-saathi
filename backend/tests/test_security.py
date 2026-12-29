"""Cross-cutting checks: nothing is reachable without sign-in unless it is on the public list."""
import re

from app.main import app

PUBLIC_PREFIXES = ("/api/auth/", "/api/health", "/api/laws", "/api/documents/templates", "/api/complaints/catalog", "/api/complaints/guide", "/api/rights", "/api/lawyers")
# routes under public prefixes that still need a login
PROTECTED_EXCEPTIONS = {
    ("POST", "/api/laws/bookmarks"), ("GET", "/api/laws/bookmarks"), ("PATCH", "/api/laws/bookmarks/{bookmark_id}"), ("DELETE", "/api/laws/bookmarks/{bookmark_id}"),
    ("GET", "/api/laws/sections/{section_id}/judgments"), ("GET", "/api/auth/me"), ("PATCH", "/api/auth/me"), ("POST", "/api/auth/change-password"),
    ("POST", "/api/rights/guides/{slug}/read"), ("GET", "/api/rights/progress"),
}
UUID = "00000000-0000-0000-0000-000000000000"


def routes():
    for path, ops in app.openapi()["paths"].items():
        for method in ops:
            if method.upper() in ("GET", "POST", "PUT", "PATCH", "DELETE"):
                yield method.upper(), path


def test_every_non_public_route_requires_authentication(client):
    checked = 0
    for method, path in routes():
        public = path.startswith(PUBLIC_PREFIXES) and (method, path) not in PROTECTED_EXCEPTIONS
        if public:
            continue
        url = re.sub(r"\{[^}]+\}", UUID, path)
        r = client.request(method, url, json={} if method in ("POST", "PUT", "PATCH") else None)
        assert r.status_code == 401, f"{method} {path} returned {r.status_code} without a token"
        checked += 1
    assert checked > 60


def test_every_admin_route_rejects_a_citizen(client):
    from tests.conftest import auth_header, make_user

    make_user(client)
    h = auth_header(client)
    n = 0
    for method, path in routes():
        if path.startswith("/api/admin"):
            r = client.request(method, re.sub(r"\{[^}]+\}", UUID, path), headers=h, json={} if method in ("POST", "PUT", "PATCH") else None)
            assert r.status_code == 403, f"{method} {path} -> {r.status_code}"
            n += 1
    assert n >= 15


def test_security_headers_and_no_cache_on_api(client):
    r = client.get("/api/health")
    assert r.headers["x-content-type-options"] == "nosniff" and r.headers["x-frame-options"] == "DENY"
    assert r.headers["cache-control"] == "no-store"


def test_oversized_body_is_rejected_early(client):
    r = client.post("/api/auth/login", content=b"x" * 100, headers={"content-length": str(50 * 1024 * 1024), "content-type": "application/json"})
    assert r.status_code == 413


def test_unhandled_errors_do_not_leak_details(client, monkeypatch):
    from app.routers import rights

    def boom(*a, **k):
        raise RuntimeError("secret database password is hunter2")

    monkeypatch.setattr(rights, "TOPICS", None)  # force a failure inside the handler
    from fastapi.testclient import TestClient

    r = TestClient(app, raise_server_exceptions=False).get("/api/rights/topics")
    assert r.status_code == 500 and "hunter2" not in r.text and "TOPICS" not in r.text and "Traceback" not in r.text


def test_sql_injection_strings_are_inert(client):
    from tests.test_laws import seed

    seed()
    for q in ["' OR 1=1 --", "'; DROP TABLE sections; --", "497) OR (1=1"]:
        assert client.get("/api/laws/search", params={"q": q}).status_code == 200
    assert client.get("/api/laws/search", params={"q": "497"}).json()["results"]  # table still there


def test_cors_only_allows_the_frontend_origin(client):
    ok = client.options("/api/health", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"})
    bad = client.options("/api/health", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert "access-control-allow-origin" not in bad.headers
