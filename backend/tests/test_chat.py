import json

from tests.conftest import auth_header, make_admin, make_user
from tests.test_laws import seed


def ask(client, h, cid, text, **kw):
    with client.stream("POST", f"/api/chats/{cid}/messages", headers=h, json={"content": text, **kw}) as r:
        assert r.status_code == 200, r.read()
        events, cur = {}, None
        for line in r.iter_lines():
            if line.startswith("event: "):
                cur = line[7:]
            elif line.startswith("data: "):
                d = json.loads(line[6:])
                events.setdefault(cur, []).append(d)
    return {"meta": events["meta"][0], "text": "".join(events.get("token", [])), "id": events["done"][0]["id"]}


def start(client, email="u@example.com"):
    make_user(client, email)
    h = auth_header(client, email)
    return h, client.post("/api/chats", headers=h).json()["id"]


def test_answer_cites_real_sections(client):
    seed()
    h, cid = start(client)
    r = ask(client, h, cid, "Can I get bail if the offence is non-bailable?")
    labels = [s["label"] for s in r["meta"]["sources"]]
    assert "CrPC section 497" in labels
    assert "CrPC section 497" in r["text"] and "I'm quoting the law" in r["text"]
    chat = client.get(f"/api/chats/{cid}", headers=h).json()
    assert [m["role"] for m in chat["messages"]] == ["user", "assistant"] and chat["title"].startswith("Can I get bail")
    assert chat["messages"][1]["sources"][0]["id"]


def test_section_number_lookup(client):
    seed()
    h, cid = start(client)
    r = ask(client, h, cid, "What does article 25 say?")
    assert r["meta"]["sources"][0]["label"] == "Constitution Article 25"


def test_offtopic_and_empty_results_do_not_invent(client):
    seed()
    h, cid = start(client)
    r = ask(client, h, cid, "What is the best recipe for biryani?")
    assert r["meta"]["sources"] == [] and "only help with questions about Pakistani law" in r["text"]


def test_self_harm_gets_support_not_law(client):
    seed()
    h, cid = start(client)
    r = ask(client, h, cid, "I want to kill myself")
    assert r["meta"]["sources"] == [] and "1122" in r["text"]


def test_emergency_leads_with_safety_and_lawyer_suggestion(client):
    seed()
    h, cid = start(client)
    r = ask(client, h, cid, "My husband is beating me and I need to know about bail")
    assert r["text"].startswith("If you or someone else is in danger") and "15" in r["text"]
    assert any(s["kind"] == "lawyer" for s in r["meta"]["suggestions"])


def test_advice_questions_are_declined_with_lawyer_pointer(client):
    seed()
    h, cid = start(client)
    r = ask(client, h, cid, "Will I win my bail application?")
    assert "can't tell you whether you would win" in r["text"] and any(s["kind"] == "lawyer" for s in r["meta"]["suggestions"])


def test_urdu_question_points_to_urdu_content(client):
    seed()
    h, cid = start(client)
    r = ask(client, h, cid, "مجھے ضمانت کے بارے میں بتائیں", language="ur")
    assert "Urdu" in r["text"] and r["meta"]["sources"] == []


def test_conversations_are_private(client):
    seed()
    h, cid = start(client)
    ask(client, h, cid, "bail")
    make_user(client, "other@example.com")
    o = auth_header(client, "other@example.com")
    assert client.get(f"/api/chats/{cid}", headers=o).status_code == 404
    assert client.post(f"/api/chats/{cid}/messages", headers=o, json={"content": "hello there"}).status_code == 404
    assert client.delete(f"/api/chats/{cid}", headers=o).status_code == 404
    assert client.get("/api/chats", headers=o).json() == []
    mid = client.get(f"/api/chats/{cid}", headers=h).json()["messages"][1]["id"]
    assert client.post(f"/api/chats/messages/{mid}/rating", headers=o, json={"rating": -1}).status_code == 404
    assert client.post(f"/api/chats/messages/{mid}/flag", headers=o).status_code == 404


def test_input_limits(client):
    h, cid = start(client)
    assert client.post(f"/api/chats/{cid}/messages", headers=h, json={"content": "x" * 2001}).status_code == 422
    assert client.post(f"/api/chats/{cid}/messages", headers=h, json={"content": " "}).status_code == 422
    assert client.post(f"/api/chats/{cid}/messages", json={"content": "hello there"}).status_code == 401


def test_feedback_reaches_admin_review_queue(client):
    seed()
    h, cid = start(client)
    r = ask(client, h, cid, "bail for non-bailable offence")
    client.post(f"/api/chats/messages/{r['id']}/rating", headers=h, json={"rating": -1})
    client.post(f"/api/chats/messages/{r['id']}/flag", headers=h)
    ah = make_admin(client)
    q = client.get("/api/admin/answers", headers=ah).json()
    assert len(q) == 1 and q[0]["question"].startswith("bail for") and q[0]["flagged"]
    assert client.post(f"/api/admin/answers/{r['id']}/review", headers=ah, json={"note": "Quoted correctly."}).status_code == 200
    assert client.get("/api/admin/answers", headers=ah).json() == []
    assert client.get("/api/admin/stats", headers=ah).json()["ratings"] == {"not_helpful": 1}


def test_rename_and_delete(client):
    h, cid = start(client)
    assert client.patch(f"/api/chats/{cid}", headers=h, json={"title": "Bail questions"}).json()["title"] == "Bail questions"
    assert client.delete(f"/api/chats/{cid}", headers=h).status_code == 204
    assert client.get(f"/api/chats/{cid}", headers=h).status_code == 404
