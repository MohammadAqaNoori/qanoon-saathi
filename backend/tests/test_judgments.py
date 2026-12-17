import io

from tests.conftest import auth_header, make_admin, make_user
from tests.test_laws import seed

BODY = "The petitioner sought pre-arrest bail. Under section 498 of the Code of Criminal Procedure the court may admit to bail. Section 497 CrPC was also considered. " + "x " * 40


def j(n=1, **kw):
    return {"citation": f"TEST {n} PLD {2020 + n}", "title": f"State v. Sample {n}", "court": "Lahore High Court", "year": 2020 + n, "principle": "Bail is the rule, jail the exception.", "body": BODY, **kw}


def test_admin_creates_and_sections_autolink(client):
    seed()
    ah = make_admin(client)
    r = client.post("/api/admin/judgments", headers=ah, json=j())
    assert r.status_code == 201, r.text
    d = client.get(f"/api/judgments/{r.json()['id']}", headers=ah).json()
    assert {s["label"] for s in d["sections"]} == {"CrPC 497", "CrPC 498"}


def test_only_admin_can_write(client):
    seed()
    make_user(client)
    h = auth_header(client)
    assert client.post("/api/admin/judgments", headers=h, json=j()).status_code == 403
    assert client.post("/api/admin/judgments", json=j()).status_code == 401
    assert client.delete("/api/admin/judgments/00000000-0000-0000-0000-000000000000", headers=h).status_code == 403


def test_duplicate_citation_and_validation(client):
    ah = make_admin(client)
    assert client.post("/api/admin/judgments", headers=ah, json=j()).status_code == 201
    assert client.post("/api/admin/judgments", headers=ah, json=j()).status_code == 409
    assert client.post("/api/admin/judgments", headers=ah, json=j(2, year=1700)).status_code == 422


def test_search_filters_and_requires_login(client):
    seed()
    ah = make_admin(client)
    client.post("/api/admin/judgments", headers=ah, json=j(1))
    client.post("/api/admin/judgments", headers=ah, json=j(2, court="Supreme Court", body="Completely different text about tenancy and eviction of a tenant from rented premises. " * 3))
    assert client.get("/api/judgments").status_code == 401
    r = client.get("/api/judgments", headers=ah, params={"q": "pre-arrest bail"}).json()
    assert [x["title"] for x in r["results"]] == ["State v. Sample 1"] and "<mark>" in r["results"][0]["snippet"]
    assert len(client.get("/api/judgments", headers=ah, params={"court": "Supreme Court"}).json()["results"]) == 1
    assert len(client.get("/api/judgments", headers=ah, params={"year_from": 2022}).json()["results"]) == 1
    assert client.get("/api/judgments", headers=ah, params={"q": "'; drop table judgments; --"}).status_code == 200


def test_similar_by_shared_sections(client):
    seed()
    ah = make_admin(client)
    a = client.post("/api/admin/judgments", headers=ah, json=j(1)).json()["id"]
    client.post("/api/admin/judgments", headers=ah, json=j(2))
    client.post("/api/admin/judgments", headers=ah, json=j(3, body="Nothing about statutes here at all, only a long discussion of facts and witnesses. " * 3))
    sim = client.get(f"/api/judgments/{a}", headers=ah).json()["similar"]
    assert [s["title"] for s in sim] == ["State v. Sample 2"] and sim[0]["shared_sections"] == 2


def test_extract_text_from_upload(client):
    ah = make_admin(client)
    text = ("The court considered the matter at length. " * 5).encode()
    r = client.post("/api/admin/judgments/extract", headers=ah, files={"file": ("a.txt", io.BytesIO(text))})
    assert r.status_code == 200 and "court considered" in r.json()["body"]
    assert client.post("/api/admin/judgments/extract", headers=ah, files={"file": ("a.exe", io.BytesIO(text))}).status_code == 422


def test_folders_are_private_and_notes_work(client):
    seed()
    ah = make_admin(client)
    jid = client.post("/api/admin/judgments", headers=ah, json=j()).json()["id"]
    make_user(client, "u@example.com")
    make_user(client, "v@example.com")
    u, v = auth_header(client, "u@example.com"), auth_header(client, "v@example.com")
    fid = client.post("/api/folders", headers=u, json={"name": "Bail research"}).json()["id"]
    assert client.post("/api/folders", headers=u, json={"name": "Bail research"}).status_code == 409
    iid = client.post(f"/api/folders/{fid}/items", headers=u, json={"judgment_id": jid, "note": "Useful on 497"}).json()["id"]
    assert client.post(f"/api/folders/{fid}/items", headers=u, json={"judgment_id": jid}).status_code == 409
    assert client.get(f"/api/folders/{fid}", headers=v).status_code == 404
    assert client.post(f"/api/folders/{fid}/items", headers=v, json={"judgment_id": jid}).status_code == 404
    assert client.patch(f"/api/folders/{fid}/items/{iid}", headers=v, json={"note": "x"}).status_code == 404
    assert client.patch(f"/api/folders/{fid}/items/{iid}", headers=u, json={"note": "Edited"}).json()["note"] == "Edited"
    assert client.get("/api/folders", headers=u).json()[0]["count"] == 1
    assert client.get("/api/folders", headers=v).json() == []
    assert client.delete(f"/api/folders/{fid}", headers=u).status_code == 204


def test_section_page_lists_judgments(client):
    seed()
    ah = make_admin(client)
    client.post("/api/admin/judgments", headers=ah, json=j())
    sid = client.get("/api/laws/search", params={"q": "497"}).json()["results"][0]["id"]
    assert len(client.get(f"/api/laws/sections/{sid}/judgments", headers=ah).json()) == 1


def test_situation_and_citation_search(client):
    make_user(client, "cit-j@t.pk")
    h = auth_header(client, "cit-j@t.pk")
    r = client.get("/api/judgments", params={"q": "someone was arrested and held without a lawyer", "mode": "situation"}, headers=h)
    assert r.status_code == 200
    r = client.get("/api/judgments", params={"q": "PLD"}, headers=h)
    assert r.status_code == 200
