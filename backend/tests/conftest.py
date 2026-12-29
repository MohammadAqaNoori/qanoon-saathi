import os
os.environ.setdefault("DISABLE_SCHEDULER", "1")
import os

# Tests always run against a separate database so they can never wipe real data.
def _test_url() -> str:
    if os.environ.get("TEST_DATABASE_URL"):
        return os.environ["TEST_DATABASE_URL"]
    from app.config import Settings  # same server and login as DATABASE_URL / .env, but the qanoon_test database
    base = Settings().database_url
    return base.rsplit("/", 1)[0] + "/qanoon_test"


os.environ["DATABASE_URL"] = _test_url()

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import mailer, ratelimit
from app.db import engine
from app.main import app


@pytest.fixture(scope="session", autouse=True)
def migrated_schema():
    from alembic import command
    from alembic.config import Config

    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture(autouse=True)
def clean_state():
    ratelimit.reset()
    mailer.outbox.clear()
    with engine.begin() as c:
        c.execute(text("truncate users, acts, judgments, glossary_terms, rights_guides, quiz_questions, scenarios restart identity cascade"))
    yield


@pytest.fixture
def client():
    return TestClient(app, base_url="http://testserver")


def token_from_mail(index=-1) -> str:
    body = mailer.outbox[index]["body"]
    return body.split("token=")[1].split()[0]


PASSWORD = "Sup3rSecret99"


def make_user(client, email="ali@example.com", role="citizen", verify=True, **extra):
    payload = {"full_name": "Ali Khan", "email": email, "password": PASSWORD, "role": role, **extra}
    r = client.post("/api/auth/register", json=payload)
    assert r.status_code == 201, r.text
    if verify:
        r = client.post("/api/auth/verify-email", json={"token": token_from_mail()})
        assert r.status_code == 200, r.text


def login(client, email="ali@example.com", password=PASSWORD):
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    return r


def auth_header(client, email="ali@example.com"):
    r = login(client, email)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def make_admin(client, email="admin@example.com"):
    make_user(client, email)
    with engine.begin() as c:
        c.execute(text("update users set role='admin' where email=:e"), {"e": email})
    return auth_header(client, email)
