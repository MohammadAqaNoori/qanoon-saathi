import io
from datetime import date, timedelta

from sqlalchemy import text

from app.db import engine
from tests.conftest import auth_header, make_user
from tests.test_lawyers import setup_lawyer, lawyer_id

CASE = {"title": "Rent recovery", "court": "Civil Court Lahore", "case_no": "CS 123/2026", "case_type": "civil", "parties": "A v B"}
PDF = b"%PDF-1.4\n%fake but with correct magic\n"


def new_case(client, h):
    r = client.post("/api/cases", headers=h, json=CASE)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def citizen(client, email="cit@example.com"):
    make_user(client, email)
    return auth_header(client, email)


def test_create_and_list_only_own(client):
    a, b = citizen(client), citizen(client, "b@example.com")
    cid = new_case(client, a)
    assert len(client.get("/api/cases", headers=a).json()) == 1
    assert client.get("/api/cases", headers=b).json() == []
    assert client.get(f"/api/cases/{cid}", headers=b).status_code == 404
    assert client.patch(f"/api/cases/{cid}", headers=b, json={"status": "closed"}).status_code == 404
    assert client.delete(f"/api/cases/{cid}", headers=b).status_code == 404
    assert client.post("/api/cases", json=CASE).status_code == 401


def test_lawyers_cannot_create_and_validation(client):
    lh = setup_lawyer(client)
    assert client.post("/api/cases", headers=lh, json=CASE).status_code == 403
    a = citizen(client)
    assert client.post("/api/cases", headers=a, json={**CASE, "case_type": "bogus"}).status_code == 422


def test_mass_assignment_ignored(client):
    a = citizen(client)
    r = client.post("/api/cases", headers=a, json={**CASE, "user_id": "00000000-0000-0000-0000-000000000000", "status": "closed"})
    assert r.status_code == 201 and r.json()["status"] == "open"


def test_hearings_and_guidance(client):
    a = citizen(client)
    cid = new_case(client, a)
    past, future = (date.today() - timedelta(days=5)).isoformat(), (date.today() + timedelta(days=9)).isoformat()
    h1 = client.post(f"/api/cases/{cid}/hearings", headers=a, json={"hearing_date": past, "purpose": "Issues", "outcome": "Adjourned"}).json()
    client.post(f"/api/cases/{cid}/hearings", headers=a, json={"hearing_date": future, "purpose": "Evidence"})
    d = client.get(f"/api/cases/{cid}", headers=a).json()
    assert [h["hearing_date"] for h in d["hearings"]] == [past, future]
    assert d["guidance"]["last_outcome"] == "Adjourned" and d["guidance"]["stages"]
    assert client.get("/api/cases", headers=a).json()[0]["next_hearing"] == future
    assert len(client.get("/api/cases/calendar", headers=a).json()) == 1
    assert client.patch(f"/api/cases/{cid}/hearings/{h1['id']}", headers=a, json={"notes": "Bring originals"}).json()["notes"] == "Bring originals"
    assert client.delete(f"/api/cases/{cid}/hearings/{h1['id']}", headers=a).status_code == 204


def test_file_upload_rules(client, tmp_path):
    a = citizen(client)
    cid = new_case(client, a)
    up = lambda name, data, h=a: client.post(f"/api/cases/{cid}/files", headers=h, files={"file": (name, io.BytesIO(data))})
    r = up("../../etc/evil.pdf", PDF)
    assert r.status_code == 201 and r.json()["name"] == "evil.pdf"
    fid = r.json()["id"]
    assert up("x.exe", b"MZ....").status_code == 415
    assert up("fake.pdf", b"not a pdf").status_code == 415
    assert up("big.pdf", PDF + b"0" * (11 * 1024 * 1024)).status_code == 413
    d = client.get(f"/api/cases/{cid}/files/{fid}", headers=a)
    assert d.status_code == 200 and d.content == PDF and "attachment" in d.headers["content-disposition"]
    with engine.begin() as c:
        stored = c.execute(text("select stored_name from case_files")).scalar()
    assert "evil" not in stored and stored.endswith(".pdf")
    # another user can't fetch it
    b = citizen(client, "b@example.com")
    assert client.get(f"/api/cases/{cid}/files/{fid}", headers=b).status_code == 404
    assert client.delete(f"/api/cases/{cid}/files/{fid}", headers=a).status_code == 204


def test_sharing_levels_and_revoke(client):
    a = citizen(client)
    lh = setup_lawyer(client)
    cid = new_case(client, a)
    lid = lawyer_id()
    assert client.get(f"/api/cases/{cid}", headers=lh).status_code == 404  # not shared yet
    s = client.post(f"/api/cases/{cid}/shares", headers=a, json={"lawyer_id": lid})
    assert s.status_code == 201
    assert client.get(f"/api/cases/{cid}", headers=lh).json()["access"] == "viewer"
    assert len(client.get("/api/cases", headers=lh).json()) == 1
    assert client.post(f"/api/cases/{cid}/hearings", headers=lh, json={"hearing_date": date.today().isoformat()}).status_code == 403
    assert client.delete(f"/api/cases/{cid}", headers=lh).status_code == 403
    assert client.post(f"/api/cases/{cid}/shares", headers=lh, json={"lawyer_id": lid}).status_code == 403
    # upgrade to editor
    client.post(f"/api/cases/{cid}/shares", headers=a, json={"lawyer_id": lid, "can_edit": True})
    assert client.post(f"/api/cases/{cid}/hearings", headers=lh, json={"hearing_date": date.today().isoformat()}).status_code == 201
    r = client.patch(f"/api/cases/{cid}", headers=lh, json={"status": "stayed", "title": "Hijacked"})
    assert r.json()["status"] == "stayed" and r.json()["title"] == "Rent recovery"  # editors can only move status
    # owner sees share, revokes
    sid = client.get(f"/api/cases/{cid}", headers=a).json()["shares"][0]["id"]
    assert client.delete(f"/api/cases/{cid}/shares/{sid}", headers=a).status_code == 204
    assert client.get(f"/api/cases/{cid}", headers=lh).status_code == 404
    assert client.get("/api/cases", headers=lh).json() == []


def test_cannot_share_with_unapproved_or_non_lawyer(client):
    a = citizen(client)
    setup_lawyer(client, approve=False)
    cid = new_case(client, a)
    assert client.post(f"/api/cases/{cid}/shares", headers=a, json={"lawyer_id": lawyer_id()}).status_code == 404
    other = citizen(client, "o@example.com")
    with engine.begin() as c:
        oid = str(c.execute(text("select id from users where email='o@example.com'")).scalar())
    assert client.post(f"/api/cases/{cid}/shares", headers=a, json={"lawyer_id": oid}).status_code == 404


def test_delete_case_removes_everything(client):
    a = citizen(client)
    cid = new_case(client, a)
    client.post(f"/api/cases/{cid}/hearings", headers=a, json={"hearing_date": date.today().isoformat()})
    client.post(f"/api/cases/{cid}/files", headers=a, files={"file": ("a.pdf", io.BytesIO(PDF))})
    assert client.delete(f"/api/cases/{cid}", headers=a).status_code == 204
    with engine.begin() as c:
        assert c.execute(text("select (select count(*) from hearings)+(select count(*) from case_files)+(select count(*) from cases)")).scalar() == 0


def test_reminders_fire_once_and_reach_shared_lawyer(client):
    from app.db import SessionLocal
    from app.reminders import send_due_reminders

    a = citizen(client)
    lh = setup_lawyer(client)
    cid = new_case(client, a)
    client.post(f"/api/cases/{cid}/shares", headers=a, json={"lawyer_id": lawyer_id()})
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    client.post(f"/api/cases/{cid}/hearings", headers=a, json={"hearing_date": tomorrow, "purpose": "Evidence"})
    far = (date.today() + timedelta(days=30)).isoformat()
    client.post(f"/api/cases/{cid}/hearings", headers=a, json={"hearing_date": far})
    with SessionLocal() as db:
        assert send_due_reminders(db, today=date.today()) == 1
        assert send_due_reminders(db, today=date.today()) == 0
    for h in (a, lh):
        assert any(i["title"].startswith("Hearing") for i in client.get("/api/notifications", headers=h).json()["items"])
