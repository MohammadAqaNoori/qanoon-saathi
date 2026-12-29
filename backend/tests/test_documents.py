from tests.conftest import auth_header, make_user

RENT = {
    "city": "Islamabad", "start_date": "2026-11-01", "landlord_name": "Nasir Mehmood", "landlord_cnic": "61101-1234567-1",
    "landlord_address": "House 5, Street 3, F-8, Islamabad", "tenant_name": "Ali Raza", "tenant_cnic": "37405-7654321-9",
    "tenant_address": "Flat 2, Blue Area, Islamabad", "property_address": "House 12, Street 9, G-9/1, Islamabad", "purpose": "Residential",
    "monthly_rent": "60000", "rent_due_day": "10th", "security_deposit": "120000", "duration_months": "11", "notice_days": "30",
}

CONTRACT = b"""SERVICE AGREEMENT
This Agreement is made on 1 January 2026 between Alpha Traders (Pvt) Ltd and Beta Services.
1. The Contractor shall deliver the goods within 30 days of the purchase order.
2. The Company may terminate this Agreement at any time without notice at its sole discretion.
3. The Contractor shall indemnify the Company against all losses. A penalty of Rs. 500,000 applies for delay.
4. This Agreement renews automatically for successive terms of 12 months.
Payment of Rs. 1,200,000 is due within 15 days of invoice."""


def login(client, email="doc@example.com"):
    make_user(client, email)
    return auth_header(client, email)


def test_templates_are_public_and_complete(client):
    r = client.get("/api/documents/templates")
    kinds = {t["kind"] for t in r.json()}
    assert {"rent_agreement", "affidavit", "legal_notice", "power_of_attorney", "employment_letter", "noc"} <= kinds


def test_generate_validates_cnic_and_required_fields(client):
    h = login(client)
    bad = {**RENT, "landlord_cnic": "123", "monthly_rent": "abc"}
    r = client.post("/api/documents/generate", json={"kind": "rent_agreement", "data": bad}, headers=h)
    assert r.status_code == 422
    fields = r.json()["detail"]["fields"]
    assert "landlord_cnic" in fields and "monthly_rent" in fields
    missing = {k: v for k, v in RENT.items() if k != "tenant_name"}
    assert "tenant_name" in client.post("/api/documents/generate", json={"kind": "rent_agreement", "data": missing}, headers=h).json()["detail"]["fields"]
    assert client.post("/api/documents/generate", json={"kind": "nope", "data": {}}, headers=h).status_code == 404


def test_generate_export_pdf_and_docx(client):
    h = login(client)
    r = client.post("/api/documents/generate", json={"kind": "rent_agreement", "data": {**RENT, "user_id": "x", "evil": "<script>"}}, headers=h)
    assert r.status_code == 201
    doc = r.json()
    assert "evil" not in doc["data"]  # unknown keys are dropped
    assert "Rs. 60,000" in doc["content"] and "Nasir Mehmood" in doc["content"]
    pdf = client.get(f"/api/documents/{doc['id']}/export?format=pdf", headers=h)
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    docx = client.get(f"/api/documents/{doc['id']}/export?format=docx", headers=h)
    assert docx.status_code == 200 and docx.content.startswith(b"PK")


def test_every_template_renders_with_minimal_valid_data(client):
    from app.documents.templates import TEMPLATES, blocks_to_text

    sample = {"text": "Sample", "textarea": "First line\nSecond line", "cnic": "12345-1234567-1", "phone": "03001234567", "date": "2026-01-15", "number": "100"}
    for t in TEMPLATES.values():
        data = {f.name: (f.options[0] if f.type == "select" else sample[f.type]) for f in t.fields}
        from app.documents.templates import validate

        clean, errors = validate(t, data)
        assert not errors, (t.kind, errors)
        assert len(blocks_to_text(t.render(clean))) > 200


def test_documents_are_private(client):
    ha = login(client, "a@example.com")
    hb = login(client, "b@example.com")
    doc = client.post("/api/documents/generate", json={"kind": "rent_agreement", "data": RENT}, headers=ha).json()
    assert client.get(f"/api/documents/{doc['id']}", headers=hb).status_code == 404
    assert client.get(f"/api/documents/{doc['id']}/export", headers=hb).status_code == 404
    assert client.delete(f"/api/documents/{doc['id']}", headers=hb).status_code == 404
    assert client.get("/api/documents", headers=hb).json() == []
    assert client.get(f"/api/documents/{doc['id']}", headers=ha).status_code == 200
    assert client.get("/api/documents").status_code == 401


def test_contract_analysis_flags_risky_clauses(client):
    h = login(client)
    r = client.post("/api/documents/analyze", files={"file": ("contract.txt", CONTRACT, "text/plain")}, headers=h)
    assert r.status_code == 201, r.text
    a = r.json()["analysis"]
    titles = {f["title"] for f in a["flags"]}
    assert {"One party decides alone", "Termination without notice", "Indemnity", "Automatic renewal"} <= titles
    assert "No governing law stated" in titles
    assert any("1,200,000" in x for x in a["key_terms"]["amounts"])
    assert a["counts"]["high"] >= 3


def test_upload_rejections(client):
    h = login(client)
    assert client.post("/api/documents/analyze", files={"file": ("x.exe", b"MZ" + b"0" * 200, "application/octet-stream")}, headers=h).status_code == 422
    assert client.post("/api/documents/analyze", files={"file": ("fake.pdf", b"not a pdf at all" * 20, "application/pdf")}, headers=h).status_code == 422
    assert client.post("/api/documents/analyze", files={"file": ("tiny.txt", b"hi", "text/plain")}, headers=h).status_code == 422
    big = b"a" * (11 * 1024 * 1024)
    assert client.post("/api/documents/analyze", files={"file": ("big.txt", big, "text/plain")}, headers=h).status_code in (413, 422)


def test_clause_fallback_without_ai(client):
    h = login(client)
    r = client.post("/api/documents/clause", json={"instruction": "the tenant will not keep pets"}, headers=h).json()
    assert r["ai"] is False and r["clause"].startswith("It is further agreed")
