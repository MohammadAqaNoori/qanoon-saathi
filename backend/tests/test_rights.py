from app.content.rights import load
from app.db import SessionLocal
from tests.conftest import auth_header, make_user
from tests.test_laws import seed


def setup_content():
    seed()
    with SessionLocal() as db:
        load(db)


def test_loader_is_idempotent(client):
    setup_content()
    with SessionLocal() as db:
        assert load(db) == {"guides": 0, "glossary": 0, "quiz": 0, "scenarios": 0}


def test_guides_languages_and_section_links(client):
    setup_content()
    en = client.get("/api/rights/guides").json()
    assert any(g["slug"] == "if-police-stop-or-arrest-you" and g["has_urdu"] for g in en)
    g = client.get("/api/rights/guides/if-police-stop-or-arrest-you").json()
    labels = [s["label"] for b in g["body"] for s in b["sections"]]
    assert "CrPC 497" in labels  # ingested sections become links; unknown ones are dropped silently
    ur = client.get("/api/rights/guides/if-police-stop-or-arrest-you", params={"lang": "ur"}).json()
    assert ur["language"] == "ur" and ur["title"] != g["title"]
    fallback = client.get("/api/rights/guides/online-safety", params={"lang": "ur"}).json()
    assert fallback["language"] == "en"
    assert client.get("/api/rights/guides/nope").status_code == 404
    assert client.get("/api/rights/guides/x", params={"lang": "fr"}).status_code == 422


def test_glossary_search(client):
    setup_content()
    assert any(t["term"] == "Bail" for t in client.get("/api/rights/glossary", params={"q": "bail"}).json())
    assert any(t["term"] == "Bail" for t in client.get("/api/rights/glossary", params={"q": "ضمانت"}).json())


def test_quiz_never_leaks_answers_and_grades_on_server(client):
    setup_content()
    qs = client.get("/api/rights/quiz", params={"topic": "arrest", "n": 3}).json()
    assert len(qs) == 3 and all("correct_index" not in q and "explanation" not in q for q in qs)
    answers = {q["id"]: 0 for q in qs}
    r = client.post("/api/rights/quiz/submit", json={"answers": answers, "topic": "arrest"}).json()
    assert r["total"] == 3 and 0 <= r["score"] <= 3 and all("explanation" in x for x in r["results"])
    assert client.post("/api/rights/quiz/submit", json={"answers": {}}).status_code == 422


def test_progress_saved_for_signed_in_users_only(client):
    setup_content()
    make_user(client)
    h = auth_header(client)
    qs = client.get("/api/rights/quiz", params={"n": 2}).json()
    client.post("/api/rights/quiz/submit", headers=h, json={"answers": {q["id"]: 1 for q in qs}})
    client.post("/api/rights/guides/online-safety/read", headers=h)
    client.post("/api/rights/guides/online-safety/read", headers=h)
    p = client.get("/api/rights/progress", headers=h).json()
    assert p["quizzes_taken"] == 1 and p["quiz_max"] == 2 and p["guides_read"] == ["online-safety"]
    assert client.get("/api/rights/progress").status_code == 401


def test_scenarios_hide_outcomes_until_chosen(client):
    setup_content()
    sc = client.get("/api/rights/scenarios").json()
    assert sc and all(isinstance(c, str) for c in sc[0]["choices"])
    r = client.post(f"/api/rights/scenarios/{sc[0]['id']}/choose", json={"index": 0}).json()
    assert "outcome" in r and r["best_index"] is not None
    assert client.post(f"/api/rights/scenarios/{sc[0]['id']}/choose", json={"index": 9}).status_code == 404


def test_law_of_the_day_is_stable(client):
    seed()
    a = client.get("/api/rights/today").json()
    assert a and a == client.get("/api/rights/today").json()
