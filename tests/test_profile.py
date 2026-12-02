from datetime import date

import pytest
from werkzeug.security import generate_password_hash

from app import app, inr
from database.db import (
    get_category_totals,
    get_db,
    get_recent_expenses,
    get_user_stats,
    init_db,
)

THIS_MONTH = date.today().strftime("%Y-%m")


@pytest.fixture
def db_path(tmp_path):
    path = str(tmp_path / "test.db")
    init_db(path)
    conn = get_db(path)
    for name, email in [("Asha", "asha@example.com"), ("Ravi", "ravi@example.com")]:
        conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name, email, generate_password_hash("secret123")),
        )
    conn.executemany(
        "INSERT INTO expenses (user_id, amount, category, date, description)"
        " VALUES (?, ?, ?, ?, ?)",
        [
            (1, 100.00, "Food", "2026-01-05", "Old lunch"),
            (1, 250.50, "Food", f"{THIS_MONTH}-02", "Fresh groceries"),
            (1, 1000.00, "Bills", f"{THIS_MONTH}-03", "Rent share"),
            (2, 9999.00, "Shopping", f"{THIS_MONTH}-04", "RAVI SECRET BUY"),
        ],
    )
    conn.commit()
    conn.close()
    return path


@pytest.fixture
def client(db_path):
    app.config.update(TESTING=True, DATABASE=db_path)
    with app.test_client() as c:
        yield c


def sign_in(client, email="asha@example.com"):
    client.post("/login", data={"email": email, "password": "secret123"})


# ---- route ---------------------------------------------------------------

def test_profile_requires_login(client):
    r = client.get("/profile")
    assert r.status_code == 302 and r.headers["Location"].endswith("/login")


def test_profile_shows_account_details(client):
    sign_in(client)
    r = client.get("/profile")
    assert r.status_code == 200
    assert b"Asha" in r.data and b"asha@example.com" in r.data
    assert b"Member since" in r.data


def test_profile_shows_totals_and_categories(client):
    sign_in(client)
    html = client.get("/profile").get_data(as_text=True)
    assert "₹1,350.50" in html          # total
    assert "₹1,250.50" in html          # this month
    assert "Spending by category" in html
    assert html.index("Bills") < html.index("Food")  # sorted by total


def test_profile_never_shows_other_users_data(client):
    sign_in(client)
    html = client.get("/profile").get_data(as_text=True)
    assert "RAVI SECRET BUY" not in html
    assert "9,999" not in html


def test_profile_empty_state(db_path, client):
    conn = get_db(db_path)
    conn.execute("DELETE FROM expenses WHERE user_id = 1")
    conn.commit()
    conn.close()
    sign_in(client)
    r = client.get("/profile")
    assert b"No expenses yet" in r.data
    assert b"/expenses/add" in r.data


# ---- db helpers ----------------------------------------------------------

def test_user_stats(db_path):
    s = get_user_stats(1, THIS_MONTH, db_path)
    assert s == {"total": 1350.5, "count": 3, "month_total": 1250.5}


def test_user_stats_empty_user(db_path):
    s = get_user_stats(999, THIS_MONTH, db_path)
    assert s == {"total": 0, "count": 0, "month_total": 0}


def test_category_totals_sorted(db_path):
    cats = get_category_totals(1, db_path)
    assert [c["category"] for c in cats] == ["Bills", "Food"]
    assert cats[1]["total"] == 350.5


def test_recent_expenses_newest_first_and_limited(db_path):
    rows = get_recent_expenses(1, 2, db_path)
    assert len(rows) == 2
    assert rows[0]["description"] == "Rent share"


# ---- inr filter ----------------------------------------------------------

@pytest.mark.parametrize(
    "value, expected",
    [
        (0, "₹0.00"),
        (5, "₹5.00"),
        (999.5, "₹999.50"),
        (1000, "₹1,000.00"),
        (123456, "₹1,23,456.00"),
        (12345678.9, "₹1,23,45,678.90"),
        (-1500, "-₹1,500.00"),
        (None, "₹0.00"),
    ],
)
def test_inr_filter(value, expected):
    assert inr(value) == expected
