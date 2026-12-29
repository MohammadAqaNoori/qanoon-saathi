import threading
from datetime import date, timedelta

from sqlalchemy import text

from app.db import engine
from tests.conftest import auth_header, make_user

LAWYER = {"city": "Lahore", "practice_areas": ["family"], "languages": ["Urdu", "English"], "experience_years": 8}


def setup_lawyer(client, email="law@example.com", approve=True, **info):
    make_user(client, email, role="lawyer", full_name="Sara Law", lawyer={"bar_council_no": "LHC-" + email.split("@")[0], "bar_council": "Punjab Bar Council", **LAWYER, **info})
    if approve:
        with engine.begin() as c:
            c.execute(text("update lawyer_profiles set status='approved' where user_id=(select id from users where email=:e)"), {"e": email})
    return auth_header(client, email)


def monday_ahead():
    d = date.today() + timedelta(days=7)
    return d + timedelta(days=(7 - d.weekday()) % 7)


def make_slots(client, h, minutes=60):
    d = monday_ahead()
    r = client.post("/api/lawyer/slots", headers=h, json={"start_date": d.isoformat(), "end_date": d.isoformat(), "weekdays": [d.weekday()], "start_time": "10:00", "end_time": "12:00", "slot_minutes": minutes})
    assert r.status_code == 201, r.text
    return r.json()


def lawyer_id(email="law@example.com"):
    with engine.begin() as c:
        return str(c.execute(text("select id from users where email=:e"), {"e": email}).scalar())


def free_slots(client, lid):
    return client.get(f"/api/lawyers/{lid}").json()["slots"]


def book(client, h, slot_id, summary="I need advice about a tenancy dispute."):
    return client.post("/api/appointments", headers=h, json={"slot_id": slot_id, "issue_summary": summary})


def test_directory_hides_unapproved(client):
    setup_lawyer(client, approve=False)
    assert client.get("/api/lawyers").json()["total"] == 0
    setup_lawyer(client, "two@example.com", city="Karachi")
    r = client.get("/api/lawyers").json()
    assert r["total"] == 1 and r["results"][0]["city"] == "Karachi"
    assert client.get("/api/lawyers", params={"city": "Lahore"}).json()["total"] == 0
    assert client.get(f"/api/lawyers/{lawyer_id()}").status_code == 404  # unapproved profile is not public


def test_slot_generation_and_idempotence(client):
    h = setup_lawyer(client)
    assert make_slots(client, h)["created"] == 2
    assert make_slots(client, h)["created"] == 0
    assert len(client.get("/api/lawyer/slots", headers=h).json()) == 2
    d = date.today() - timedelta(days=1)
    r = client.post("/api/lawyer/slots", headers=h, json={"start_date": d.isoformat(), "end_date": d.isoformat(), "weekdays": [0, 1, 2, 3, 4, 5, 6], "start_time": "10:00", "end_time": "11:00", "slot_minutes": 30})
    assert r.status_code == 422


def test_only_lawyers_manage_slots_and_book(client):
    h = setup_lawyer(client)
    make_slots(client, h)
    make_user(client, "cit@example.com")
    c = auth_header(client, "cit@example.com")
    assert client.post("/api/lawyer/slots", headers=c, json={}).status_code == 403
    assert client.get("/api/lawyer/profile", headers=c).status_code == 403
    sid = free_slots(client, lawyer_id())[0]["id"]
    assert book(client, h, sid).status_code == 403  # lawyers can't book
    assert client.post("/api/appointments", json={"slot_id": sid, "issue_summary": "x" * 20}).status_code == 401


def test_booking_flow_and_notifications(client):
    lh = setup_lawyer(client)
    make_slots(client, lh)
    make_user(client, "cit@example.com")
    ch = auth_header(client, "cit@example.com")
    sid = free_slots(client, lawyer_id())[0]["id"]
    r = book(client, ch, sid)
    assert r.status_code == 201 and r.json()["status"] == "pending"
    assert len(free_slots(client, lawyer_id())) == 1  # the booked slot disappears
    n = client.get("/api/notifications", headers=lh).json()
    assert n["unread"] == 1 and n["items"][0]["title"] == "New consultation request"
    assert client.post("/api/notifications/read-all", headers=lh).status_code == 204
    assert client.get("/api/notifications", headers=lh).json()["unread"] == 0
    aid = r.json()["id"]
    r = client.patch(f"/api/appointments/{aid}", headers=lh, json={"action": "confirm"})
    assert r.json()["status"] == "confirmed"
    assert any(i["title"] == "Appointment confirmed" for i in client.get("/api/notifications", headers=ch).json()["items"])


def test_double_booking_is_rejected(client):
    lh = setup_lawyer(client)
    make_slots(client, lh)
    for e in ("a@example.com", "b@example.com"):
        make_user(client, e)
    sid = free_slots(client, lawyer_id())[0]["id"]
    assert book(client, auth_header(client, "a@example.com"), sid).status_code == 201
    assert book(client, auth_header(client, "b@example.com"), sid).status_code == 409


def test_concurrent_booking_only_one_wins(client):
    from fastapi.testclient import TestClient
    from app.main import app

    lh = setup_lawyer(client)
    make_slots(client, lh)
    heads = []
    for i in range(4):
        e = f"c{i}@example.com"
        make_user(client, e)
        heads.append(auth_header(client, e))
    sid = free_slots(client, lawyer_id())[0]["id"]
    codes = []

    def go(h):
        with TestClient(app) as c:
            codes.append(book(c, h, sid).status_code)

    ts = [threading.Thread(target=go, args=(h,)) for h in heads]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert sorted(codes) == [201, 409, 409, 409]


def test_appointment_ownership(client):
    lh = setup_lawyer(client)
    setup_lawyer(client, "other@example.com")
    make_slots(client, lh)
    make_user(client, "cit@example.com")
    make_user(client, "snoop@example.com")
    sid = free_slots(client, lawyer_id())[0]["id"]
    aid = book(client, auth_header(client, "cit@example.com"), sid).json()["id"]
    for who in ("snoop@example.com", "other@example.com"):
        h = auth_header(client, who)
        assert client.patch(f"/api/appointments/{aid}", headers=h, json={"action": "cancel"}).status_code == 404
        assert client.get("/api/appointments", headers=h).json() == []
    # a citizen can't confirm their own request
    assert client.patch(f"/api/appointments/{aid}", headers=auth_header(client, "cit@example.com"), json={"action": "confirm"}).status_code == 409


def test_transitions_and_review_rules(client):
    lh = setup_lawyer(client)
    make_slots(client, lh)
    make_user(client, "cit@example.com")
    ch = auth_header(client, "cit@example.com")
    sid = free_slots(client, lawyer_id())[0]["id"]
    aid = book(client, ch, sid).json()["id"]
    assert client.post(f"/api/appointments/{aid}/review", headers=ch, json={"rating": 5}).status_code == 409  # not completed
    assert client.patch(f"/api/appointments/{aid}", headers=lh, json={"action": "complete"}).status_code == 409  # still pending
    client.patch(f"/api/appointments/{aid}", headers=lh, json={"action": "confirm"})
    assert client.patch(f"/api/appointments/{aid}", headers=lh, json={"action": "complete"}).status_code == 409  # in the future
    with engine.begin() as c:
        c.execute(text("update availability_slots set starts_at = now() - interval '2 hours', ends_at = now() - interval '1 hour' where id=:i"), {"i": sid})
    assert client.patch(f"/api/appointments/{aid}", headers=lh, json={"action": "complete"}).json()["status"] == "completed"
    assert client.patch(f"/api/appointments/{aid}", headers=ch, json={"action": "cancel"}).status_code == 409
    assert client.post(f"/api/appointments/{aid}/review", headers=ch, json={"rating": 6}).status_code == 422
    assert client.post(f"/api/appointments/{aid}/review", headers=ch, json={"rating": 4, "comment": "Clear advice"}).status_code == 201
    assert client.post(f"/api/appointments/{aid}/review", headers=ch, json={"rating": 5}).status_code == 409
    assert client.post(f"/api/appointments/{aid}/review", headers=lh, json={"rating": 5}).status_code == 403
    lawyer = client.get(f"/api/lawyers/{lawyer_id()}").json()
    assert lawyer["rating_avg"] == 4.0 and lawyer["rating_count"] == 1


def test_cancel_frees_slot_and_decline(client):
    lh = setup_lawyer(client)
    make_slots(client, lh)
    make_user(client, "cit@example.com")
    ch = auth_header(client, "cit@example.com")
    sid = free_slots(client, lawyer_id())[0]["id"]
    aid = book(client, ch, sid).json()["id"]
    assert client.patch(f"/api/appointments/{aid}", headers=ch, json={"action": "cancel"}).json()["status"] == "cancelled"
    assert sid in [s["id"] for s in free_slots(client, lawyer_id())]
    aid2 = book(client, ch, sid).json()["id"]
    assert client.patch(f"/api/appointments/{aid2}", headers=lh, json={"action": "decline", "note": "Unavailable"}).json()["status"] == "declined"


def test_reschedule_only_own_slots_and_delete_guard(client):
    lh = setup_lawyer(client)
    make_slots(client, lh)
    make_user(client, "cit@example.com")
    ch = auth_header(client, "cit@example.com")
    s1, s2 = [s["id"] for s in free_slots(client, lawyer_id())]
    aid = book(client, ch, s1).json()["id"]
    assert client.delete(f"/api/lawyer/slots/{s1}", headers=lh).status_code == 409
    r = client.patch(f"/api/appointments/{aid}", headers=lh, json={"action": "reschedule", "new_slot_id": s2})
    assert r.status_code == 200 and r.json()["status"] == "confirmed"
    assert client.delete(f"/api/lawyer/slots/{s1}", headers=lh).status_code == 204
    # another lawyer cannot delete or use these slots
    oh = setup_lawyer(client, "other@example.com")
    assert client.delete(f"/api/lawyer/slots/{s2}", headers=oh).status_code == 404


def test_profile_update_allowlist(client):
    h = setup_lawyer(client)
    r = client.put("/api/lawyer/profile", headers=h, json={**LAWYER, "bio": "Family law.", "status": "approved", "rating_avg": 5})
    assert r.status_code == 200
    with engine.begin() as c:
        row = c.execute(text("select rating_avg, bio from lawyer_profiles")).one()
    assert float(row[0]) == 0 and row[1] == "Family law."
    assert client.put("/api/lawyer/profile", headers=h, json={**LAWYER, "practice_areas": ["astrology"]}).status_code == 422


def test_notifications_are_private(client):
    lh = setup_lawyer(client)
    make_slots(client, lh)
    make_user(client, "cit@example.com")
    make_user(client, "snoop@example.com")
    book(client, auth_header(client, "cit@example.com"), free_slots(client, lawyer_id())[0]["id"])
    with engine.begin() as c:
        nid = c.execute(text("select id from notifications limit 1")).scalar()
    sh = auth_header(client, "snoop@example.com")
    client.post(f"/api/notifications/{nid}/read", headers=sh)
    with engine.begin() as c:
        assert c.execute(text("select read_at from notifications where id=:i"), {"i": nid}).scalar() is None
