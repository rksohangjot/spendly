import pytest

from app import app
from database.db import get_db, init_db


@pytest.fixture
def client(tmp_path):
    path = str(tmp_path / "test.db")
    init_db(path)
    app.config.update(TESTING=True, DATABASE=path)
    with app.test_client() as c:
        yield c


def post(client, **overrides):
    data = {"name": "Asha", "email": "asha@example.com", "password": "secret123"}
    data.update(overrides)
    return client.post("/register", data=data)


def users(client):
    conn = get_db(app.config["DATABASE"])
    rows = conn.execute("SELECT * FROM users").fetchall()
    conn.close()
    return rows


def test_get_renders_form(client):
    r = client.get("/register")
    assert r.status_code == 200
    assert b"Create your account" in r.data


def test_valid_signup_creates_hashed_user_and_redirects(client):
    r = post(client)
    assert r.status_code == 302
    assert r.headers["Location"].endswith("/login")
    rows = users(client)
    assert len(rows) == 1
    assert rows[0]["password_hash"] != "secret123"


def test_success_flash_shown_on_login(client):
    r = client.post(
        "/register",
        data={"name": "Asha", "email": "a@b.co", "password": "secret123"},
        follow_redirects=True,
    )
    assert b"Account created" in r.data


def test_email_normalised_to_lowercase(client):
    post(client, email="  Asha@Example.COM ")
    assert users(client)[0]["email"] == "asha@example.com"


def test_duplicate_email_rejected(client):
    post(client)
    r = post(client, email="ASHA@example.com")
    assert r.status_code == 400
    assert b"already exists" in r.data
    assert len(users(client)) == 1


@pytest.mark.parametrize(
    "overrides, message",
    [
        ({"name": "   "}, b"enter your name"),
        ({"email": "not-an-email"}, b"valid email"),
        ({"password": "short"}, b"at least 8"),
    ],
)
def test_invalid_input_rejected(client, overrides, message):
    r = post(client, **overrides)
    assert r.status_code == 400
    assert message in r.data
    assert users(client) == []


def test_form_keeps_name_and_email_on_error(client):
    r = post(client, password="short")
    assert b'value="Asha"' in r.data
    assert b'value="asha@example.com"' in r.data
