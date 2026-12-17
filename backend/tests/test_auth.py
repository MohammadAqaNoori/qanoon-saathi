from sqlalchemy import text

from app.db import engine
from tests.conftest import PASSWORD, auth_header, login, make_admin, make_user, token_from_mail

XHR = {"X-Requested-With": "fetch"}


def test_register_requires_verification_before_login(client):
    make_user(client, verify=False)
    r = login(client)
    assert r.status_code == 403
    r = client.post("/api/auth/verify-email", json={"token": token_from_mail()})
    assert r.status_code == 200
    assert login(client).status_code == 200


def test_verification_token_is_single_use(client):
    make_user(client, verify=False)
    tok = token_from_mail()
    assert client.post("/api/auth/verify-email", json={"token": tok}).status_code == 200
    assert client.post("/api/auth/verify-email", json={"token": tok}).status_code == 400


def test_admin_role_cannot_be_self_assigned(client):
    r = client.post("/api/auth/register", json={"full_name": "Eve Hacker", "email": "eve@example.com", "password": PASSWORD, "role": "admin"})
    assert r.status_code == 422


def test_duplicate_registration_does_not_reveal_account(client):
    make_user(client)
    r = client.post("/api/auth/register", json={"full_name": "Ali Khan", "email": "ALI@example.com", "password": PASSWORD})
    assert r.status_code == 201


def test_weak_password_rejected(client):
    r = client.post("/api/auth/register", json={"full_name": "Ali Khan", "email": "a@example.com", "password": "short1"})
    assert r.status_code == 422


def test_login_errors_are_identical_for_unknown_and_wrong_password(client):
    make_user(client)
    a = login(client, "nobody@example.com")
    b = login(client, password="WrongPass123")
    assert a.status_code == b.status_code == 401
    assert a.json() == b.json()


def test_lockout_after_repeated_failures(client):
    make_user(client)
    for _ in range(5):
        assert login(client, password="WrongPass123").status_code == 401
    assert login(client).status_code == 429  # even the right password is refused while locked


def test_me_requires_token_and_ignores_forged_role(client):
    assert client.get("/api/auth/me").status_code == 401
    make_user(client)
    h = auth_header(client)
    r = client.patch("/api/auth/me", json={"full_name": "Ali K", "role": "admin"}, headers=h)
    assert r.status_code == 200
    assert r.json()["role"] == "citizen"
    assert r.json()["full_name"] == "Ali K"


def test_refresh_rotation_and_replay_detection(client):
    make_user(client)
    login(client)
    old = client.cookies.get("qs_refresh")
    assert client.post("/api/auth/refresh").status_code == 403  # missing XHR header
    r = client.post("/api/auth/refresh", headers=XHR)
    assert r.status_code == 200
    new = client.cookies.get("qs_refresh")
    assert new != old
    # Replaying the rotated token revokes the whole family, including the newest token.
    client.cookies.set("qs_refresh", old, path="/api/auth")
    assert client.post("/api/auth/refresh", headers=XHR).status_code == 401
    client.cookies.set("qs_refresh", new, path="/api/auth")
    assert client.post("/api/auth/refresh", headers=XHR).status_code == 401


def test_logout_revokes_refresh(client):
    make_user(client)
    login(client)
    assert client.post("/api/auth/logout", headers=XHR).status_code == 204
    assert client.post("/api/auth/refresh", headers=XHR).status_code == 401


def test_suspended_user_is_blocked_immediately(client):
    make_user(client)
    h = auth_header(client)
    with engine.begin() as c:
        c.execute(text("update users set is_active=false"))
    assert client.get("/api/auth/me", headers=h).status_code == 401


def test_password_reset_flow_revokes_sessions(client):
    make_user(client)
    login(client)
    client.post("/api/auth/forgot-password", json={"email": "ali@example.com"})
    tok = token_from_mail()
    assert client.post("/api/auth/reset-password", json={"token": tok, "password": "BrandNew1234"}).status_code == 200
    assert client.post("/api/auth/reset-password", json={"token": tok, "password": "BrandNew1234"}).status_code == 400
    assert client.post("/api/auth/refresh", headers=XHR).status_code == 401
    assert login(client, password=PASSWORD).status_code == 401
    assert login(client, password="BrandNew1234").status_code == 200


def test_lawyer_registration_creates_pending_profile(client):
    info = {"bar_council": "Punjab Bar Council", "bar_council_no": "PB-1234", "city": "Lahore", "practice_areas": ["family"], "experience_years": 4}
    make_user(client, "law@example.com", role="lawyer", lawyer=info)
    with engine.connect() as c:
        status = c.execute(text("select status from lawyer_profiles")).scalar_one()
    assert status == "pending"


def test_security_headers_present(client):
    r = client.get("/api/health")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
