import pytest
from werkzeug.security import generate_password_hash

from app import app
from database.db import get_db, init_db


@pytest.fixture
def client(tmp_path):
    path = str(tmp_path / "test.db")
    init_db(path)
    conn = get_db(path)
    conn.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        ("Asha", "asha@example.com", generate_password_hash("secret123")),
    )
    conn.commit()
    conn.close()
    app.config.update(TESTING=True, DATABASE=path)
    with app.test_client() as c:
        yield c


def login(client, email="asha@example.com", password="secret123", **kw):
    return client.post("/login", data={"email": email, "password": password}, **kw)


def test_login_page_renders(client):
    assert client.get("/login").status_code == 200


def test_successful_login_sets_session_and_redirects(client):
    r = login(client)
    assert r.status_code == 302
    assert r.headers["Location"].endswith("/profile")
    with client.session_transaction() as s:
        assert s["user_id"] == 1


def test_email_is_case_and_whitespace_insensitive(client):
    assert login(client, email="  ASHA@Example.com ").status_code == 302


def test_wrong_password_and_unknown_email_give_same_error(client):
    bad_pw = login(client, password="wrong-password")
    unknown = login(client, email="nobody@example.com")
    for r in (bad_pw, unknown):
        assert r.status_code == 401
        assert b"Invalid email or password" in r.data
    with client.session_transaction() as s:
        assert "user_id" not in s


def test_failed_login_keeps_email(client):
    r = login(client, password="wrong-password")
    assert b'value="asha@example.com"' in r.data


def test_logout_clears_session(client):
    login(client)
    r = client.post("/logout", follow_redirects=True)
    assert b"signed out" in r.data
    with client.session_transaction() as s:
        assert "user_id" not in s


def test_logout_rejects_get(client):
    assert client.get("/logout").status_code == 405


@pytest.mark.parametrize(
    "path", ["/profile", "/expenses/add", "/expenses/1/edit", "/expenses/1/delete"]
)
def test_protected_routes_redirect_when_logged_out(client, path):
    r = client.get(path)
    assert r.status_code == 302
    assert r.headers["Location"].endswith("/login")


def test_protected_route_works_when_logged_in(client):
    login(client)
    assert client.get("/profile").status_code == 200


@pytest.mark.parametrize("path", ["/login", "/register"])
def test_auth_pages_redirect_when_logged_in(client, path):
    login(client)
    r = client.get(path)
    assert r.status_code == 302
    assert r.headers["Location"].endswith("/profile")


def test_navbar_reflects_login_state(client):
    out = client.get("/")
    assert b"Sign in" in out.data and b"Sign out" not in out.data
    login(client)
    inn = client.get("/")
    assert b"Sign out" in inn.data and b"Asha" in inn.data
    assert b"Get started" not in inn.data


def test_stale_session_for_deleted_user_is_dropped(client):
    login(client)
    conn = get_db(app.config["DATABASE"])
    conn.execute("DELETE FROM users")
    conn.commit()
    conn.close()
    r = client.get("/profile")
    assert r.status_code == 302
    with client.session_transaction() as s:
        assert "user_id" not in s
