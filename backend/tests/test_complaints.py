from tests.conftest import auth_header, make_user

APPLICANT = {"applicant_name": "Ali Khan", "cnic": "35202-1234567-1", "phone": "03001234567", "address": "House 1, Street 2, Lahore", "facts": "On 1 October my phone was stolen.\nI have the receipt.", "authority_name": "Police Station Gulberg, Lahore"}


def test_catalog_and_guide_are_public(client):
    cat = client.get("/api/complaints/catalog").json()
    assert len(cat) >= 8
    r = client.post("/api/complaints/guide", json={"category": "police", "answers": {"severity": "minor", "fir_status": "refused"}})
    assert r.status_code == 200 and r.json()["needs_lawyer"] and "22-A" in " ".join(s["detail"] for s in r.json()["steps"])


def test_guide_validation(client):
    assert client.post("/api/complaints/guide", json={"category": "nope", "answers": {}}).status_code == 404
    assert client.post("/api/complaints/guide", json={"category": "cyber", "answers": {"kind": "bogus"}}).status_code == 422
    assert client.post("/api/complaints/guide", json={"category": "cyber", "answers": {}}).status_code == 422


def test_every_category_combination_resolves(client):
    import itertools
    for c in client.get("/api/complaints/catalog").json():
        for combo in itertools.product(*[[(q["id"], o["value"]) for o in q["options"]] for q in c["questions"]]):
            r = client.post("/api/complaints/guide", json={"category": c["key"], "answers": dict(combo)})
            assert r.status_code == 200 and r.json()["steps"], (c["key"], combo)


def test_save_creates_draft_document_and_progress(client):
    make_user(client)
    h = auth_header(client)
    r = client.post("/api/complaints", headers=h, json={"category": "police", "answers": {"severity": "minor", "fir_status": "none"}, **APPLICANT})
    assert r.status_code == 201, r.text
    c = r.json()
    assert "Station House Officer" in c["draft"] and "phone was stolen" in c["draft"]
    assert client.get(f"/api/documents/{c['document_id']}", headers=h).status_code == 200
    r = client.patch(f"/api/complaints/{c['id']}/steps", headers=h, json={"index": 0, "done": True})
    assert r.json()["progress"][0] == 1
    assert client.patch(f"/api/complaints/{c['id']}/steps", headers=h, json={"index": 99, "done": True}).status_code == 422
    assert client.get(f"/api/complaints/{c['id']}", headers=h).json()["steps"][0]["done"] is True


def test_saved_guides_are_private(client):
    make_user(client)
    make_user(client, "b@example.com")
    a, b = auth_header(client), auth_header(client, "b@example.com")
    cid = client.post("/api/complaints", headers=a, json={"category": "cyber", "answers": {"kind": "money"}, **APPLICANT}).json()["id"]
    assert client.get(f"/api/complaints/{cid}", headers=b).status_code == 404
    assert client.patch(f"/api/complaints/{cid}/steps", headers=b, json={"index": 0, "done": True}).status_code == 404
    assert client.delete(f"/api/complaints/{cid}", headers=b).status_code == 404
    assert client.get("/api/complaints", headers=b).json() == []
    assert client.post("/api/complaints", json={}).status_code == 401


def test_save_rejects_bad_applicant_details(client):
    make_user(client)
    h = auth_header(client)
    r = client.post("/api/complaints", headers=h, json={"category": "cyber", "answers": {"kind": "money"}, **APPLICANT, "cnic": "123"})
    assert r.status_code == 422


def test_every_category_has_time_and_cost_estimate(client):
    from app.complaints.catalog import BY_KEY, ESTIMATES
    assert set(BY_KEY) <= set(ESTIMATES), set(BY_KEY) - set(ESTIMATES)
    r = client.post("/api/complaints/guide", json={"category": "police", "answers": {"severity": "minor", "fir_status": "refused"}})
    assert r.json()["estimate"]["timeline"] and r.json()["estimate"]["cost"]
