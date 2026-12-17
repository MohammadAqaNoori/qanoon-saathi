import io

from sqlalchemy import text

from app.db import engine
from tests.conftest import auth_header, login, make_admin, make_user
from tests.test_lawyers import lawyer_id, setup_lawyer

STATUTE = "\n".join(f"{n}. Heading number {n}. This is the body of section {n} which says something fairly long so the parser is happy with it." for n in range(1, 13)) * 1


def test_every_admin_route_rejects_non_admins(client):
    make_user(client)
    h = auth_header(client)
    for method, path in [("get", "/api/admin/stats"), ("get", "/api/admin/lawyers"), ("get", "/api/admin/users"), ("get", "/api/admin/audit"), ("get", "/api/admin/laws"), ("get", "/api/admin/answers")]:
        assert getattr(client, method)(path, headers=h).status_code == 403, path
        assert getattr(client, method)(path).status_code == 401, path
    assert client.post("/api/admin/lawyers/00000000-0000-0000-0000-000000000000/decision", headers=h, json={"decision": "approve"}).status_code == 403
    assert client.patch("/api/admin/users/00000000-0000-0000-0000-000000000000", headers=h, json={"make_admin": True}).status_code == 403


def test_stats_shape(client):
    ah = make_admin(client)
    s = client.get("/api/admin/stats", headers=ah).json()
    assert s["users"]["admin"] == 1 and len(s["signups"]) == 30 and "laws" in s


def test_lawyer_approval_flow(client):
    ah = make_admin(client)
    setup_lawyer(client, approve=False)
    pend = client.get("/api/admin/lawyers", headers=ah).json()
    assert len(pend) == 1 and pend[0]["bar_council_no"].startswith("LHC-")
    assert client.post(f"/api/admin/lawyers/{lawyer_id()}/decision", headers=ah, json={"decision": "reject"}).status_code == 422
    assert client.post(f"/api/admin/lawyers/{lawyer_id()}/decision", headers=ah, json={"decision": "reject", "reason": "Licence number not found"}).status_code == 200
    lh = auth_header(client, "law@example.com")
    assert client.get("/api/lawyer/profile", headers=lh).json()["rejection_reason"] == "Licence number not found"
    assert client.get("/api/lawyers").json()["total"] == 0
    client.post(f"/api/admin/lawyers/{lawyer_id()}/decision", headers=ah, json={"decision": "approve"})
    assert client.get("/api/lawyers").json()["total"] == 1
    assert any(i["title"].startswith("Your profile is verified") for i in client.get("/api/notifications", headers=lh).json()["items"])
    actions = [a["action"] for a in client.get("/api/admin/audit", headers=ah).json()["results"]]
    assert "lawyer.approve" in actions and "lawyer.reject" in actions


def test_suspending_a_user_ends_sessions_immediately(client):
    ah = make_admin(client)
    make_user(client, "bob@example.com")
    bh = auth_header(client, "bob@example.com")
    with engine.begin() as c:
        bid = str(c.execute(text("select id from users where email='bob@example.com'")).scalar())
    assert client.patch(f"/api/admin/users/{bid}", headers=ah, json={"is_active": False}).status_code == 200
    assert client.get("/api/auth/me", headers=bh).status_code == 401
    assert login(client, "bob@example.com").status_code in (401, 403)
    client.patch(f"/api/admin/users/{bid}", headers=ah, json={"is_active": True})
    assert login(client, "bob@example.com").status_code == 200


def test_admin_cannot_modify_self_and_promotion_rules(client):
    ah = make_admin(client)
    with engine.begin() as c:
        me = str(c.execute(text("select id from users where email='admin@example.com'")).scalar())
    assert client.patch(f"/api/admin/users/{me}", headers=ah, json={"is_active": False}).status_code == 409
    assert client.patch(f"/api/admin/users/{me}", headers=ah, json={"make_admin": False}).status_code == 409
    setup_lawyer(client)
    assert client.patch(f"/api/admin/users/{lawyer_id()}", headers=ah, json={"make_admin": True}).status_code == 409  # lawyers can't be promoted
    make_user(client, "c@example.com")
    with engine.begin() as c:
        cid = str(c.execute(text("select id from users where email='c@example.com'")).scalar())
    assert client.patch(f"/api/admin/users/{cid}", headers=ah, json={"make_admin": True}).json()["role"] == "admin"


def test_user_search(client):
    ah = make_admin(client)
    make_user(client, "zed@example.com")
    r = client.get("/api/admin/users", headers=ah, params={"q": "zed"}).json()
    assert r["total"] == 1 and r["results"][0]["email"] == "zed@example.com"


def test_law_upload_preview_then_commit(client):
    ah = make_admin(client)
    form = {"short_name": "TestAct", "title": "The Test Act, 2020", "year": "2020", "category": "civil"}
    f = lambda: {"file": ("act.txt", io.BytesIO((STATUTE * 3).encode()))}  # noqa: E731
    p = client.post("/api/admin/laws/preview", headers=ah, data=form, files=f())
    assert p.status_code == 200, p.text
    assert p.json()["count"] >= 5 and client.get("/api/laws/acts").json() == []  # preview saves nothing
    c = client.post("/api/admin/laws/commit", headers=ah, data=form, files=f())
    assert c.status_code == 201
    acts = client.get("/api/admin/laws", headers=ah).json()
    assert acts[0]["short_name"] == "TestAct" and acts[0]["sections"] >= 5
    client.patch(f"/api/admin/laws/{acts[0]['id']}", headers=ah, json={"is_active": False})
    assert client.get("/api/laws/acts").json() == []  # inactive laws disappear from the public library
    # re-uploading updates in place and bumps the version
    client.post("/api/admin/laws/commit", headers=ah, data=form, files=f())
    assert client.get("/api/admin/laws", headers=ah).json()[0]["version"] == 2


def test_law_upload_rejects_bad_files(client):
    ah = make_admin(client)
    form = {"short_name": "X", "title": "The X Act", "category": "civil"}
    assert client.post("/api/admin/laws/preview", headers=ah, data=form, files={"file": ("a.exe", io.BytesIO(b"MZ" * 400))}).status_code == 415
    assert client.post("/api/admin/laws/preview", headers=ah, data=form, files={"file": ("a.pdf", io.BytesIO(b"nope" * 400))}).status_code == 415
    assert client.post("/api/admin/laws/preview", headers=ah, data={**form, "category": "bogus"}, files={"file": ("a.txt", io.BytesIO(STATUTE.encode() * 3))}).status_code == 422
    assert client.post("/api/admin/laws/preview", headers=ah, data=form, files={"file": ("a.txt", io.BytesIO(b"just a short note, not a statute " * 20))}).status_code == 422


def test_stats_include_popular_sections_and_question_series(client):
    make_admin(client)
    h = auth_header(client, "admin@example.com")
    s = client.get("/api/admin/stats", headers=h).json()
    assert "popular_sections" in s and len(s["questions"]) == 30
