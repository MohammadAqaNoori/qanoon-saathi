from sqlalchemy import text

from app.db import SessionLocal
from app.models import Act, Section
from tests.conftest import auth_header, make_user


def seed():
    with SessionLocal() as db:
        crpc = Act(short_name="CrPC", title="Code of Criminal Procedure, 1898", year=1898, category="criminal")
        const = Act(short_name="Constitution", title="Constitution of Pakistan", year=1973, category="constitutional")
        db.add_all([crpc, const])
        db.flush()
        db.add_all([
            Section(act_id=crpc.id, section_no="497", position=1, chapter="CHAPTER XXXIX", title="When bail may be taken in case of non-bailable offence", body="When any person accused of any non-bailable offence is arrested he may be released on bail."),
            Section(act_id=crpc.id, section_no="498", position=2, chapter="CHAPTER XXXIX", title="Power to direct admission to bail", body="A High Court or Court of Session may direct that any person be admitted to bail."),
            Section(act_id=const.id, section_no="25", position=1, title="Equality of citizens", body="All citizens are equal before law and are entitled to equal protection of law."),
            Section(act_id=const.id, section_no="10-A", position=2, title="Right to fair trial", body="For the determination of his civil rights a person shall be entitled to a fair trial."),
        ])
        db.commit()


def test_search_by_problem_text(client):
    seed()
    r = client.get("/api/laws/search", params={"q": "bail non-bailable"})
    assert r.status_code == 200
    first = r.json()["results"][0]
    assert first["act"] == "CrPC" and first["section_no"] == "497"
    assert "<mark>" in first["snippet"]


def test_search_by_section_number_variants(client):
    seed()
    for q in ["497", "section 497", "s. 497"]:
        res = client.get("/api/laws/search", params={"q": q}).json()["results"]
        assert res[0]["section_no"] == "497" and res[0]["match"] == "exact"
    res = client.get("/api/laws/search", params={"q": "article 10A"}).json()["results"]
    assert res[0]["section_no"] == "10-A"


def test_search_category_filter_and_fuzzy_title(client):
    seed()
    res = client.get("/api/laws/search", params={"q": "equal", "category": "criminal"}).json()["results"]
    assert res == []
    res = client.get("/api/laws/search", params={"q": "Equalty of citizens"}).json()["results"]  # typo
    assert any(r["section_no"] == "25" for r in res)


def test_search_limits_and_injection_safe(client):
    seed()
    assert client.get("/api/laws/search", params={"q": "x", "limit": 500}).status_code == 422
    r = client.get("/api/laws/search", params={"q": "'; drop table sections; --"})
    assert r.status_code == 200
    with SessionLocal() as db:
        assert db.execute(text("select count(*) from sections")).scalar() == 4


def test_browse_act_groups_by_chapter_and_section_navigation(client):
    seed()
    acts = client.get("/api/laws/acts").json()
    crpc = next(a for a in acts if a["short_name"] == "CrPC")
    assert crpc["section_count"] == 2
    detail = client.get(f"/api/laws/acts/{crpc['id']}").json()
    assert detail["chapters"][0]["name"] == "CHAPTER XXXIX" and len(detail["chapters"][0]["sections"]) == 2
    sid = detail["chapters"][0]["sections"][0]["id"]
    sec = client.get(f"/api/laws/sections/{sid}").json()
    assert sec["previous"] is None and sec["next"]["section_no"] == "498"
    assert sec["bookmark"] is None


def test_bookmarks_require_login_and_are_private(client):
    seed()
    sid = client.get("/api/laws/search", params={"q": "497"}).json()["results"][0]["id"]
    assert client.post("/api/laws/bookmarks", json={"section_id": sid}).status_code == 401

    make_user(client, "a@example.com")
    ha = auth_header(client, "a@example.com")
    made = client.post("/api/laws/bookmarks", json={"section_id": sid, "note": "bail basics"}, headers=ha)
    assert made.status_code == 201
    again = client.post("/api/laws/bookmarks", json={"section_id": sid}, headers=ha)
    assert again.json()["id"] == made.json()["id"]  # idempotent
    assert client.get(f"/api/laws/sections/{sid}", headers=ha).json()["bookmark"]["note"] == "bail basics"

    make_user(client, "b@example.com")
    hb = auth_header(client, "b@example.com")
    bid = made.json()["id"]
    assert client.get("/api/laws/bookmarks", headers=hb).json() == []
    assert client.patch(f"/api/laws/bookmarks/{bid}", json={"note": "stolen"}, headers=hb).status_code == 404
    assert client.delete(f"/api/laws/bookmarks/{bid}", headers=hb).status_code == 404
    assert len(client.get("/api/laws/bookmarks", headers=ha).json()) == 1
    assert client.delete(f"/api/laws/bookmarks/{bid}", headers=ha).status_code == 204
