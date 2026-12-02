import sqlite3

import pytest

from database.db import get_db, init_db, seed_db


@pytest.fixture
def db_path(tmp_path):
    path = str(tmp_path / "test.db")
    init_db(path)
    return path


def test_tables_created(db_path):
    conn = get_db(db_path)
    names = {
        r["name"]
        for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    conn.close()
    assert {"users", "expenses"} <= names


def test_init_db_is_idempotent(db_path):
    init_db(db_path)  # second call must not raise


def test_row_factory_and_foreign_keys(db_path):
    conn = get_db(db_path)
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert conn.execute("SELECT 1 AS one").fetchone()["one"] == 1
    conn.close()


def test_foreign_key_enforced(db_path):
    conn = get_db(db_path)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO expenses (user_id, amount, category, date)"
            " VALUES (999, 10, 'Food', '2026-03-01')"
        )
    conn.close()


def test_invalid_category_rejected(db_path):
    seed_db(db_path)
    conn = get_db(db_path)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO expenses (user_id, amount, category, date)"
            " VALUES (1, 10, 'Gambling', '2026-03-01')"
        )
    conn.close()


def test_seed_hashes_password_and_is_idempotent(db_path):
    seed_db(db_path)
    seed_db(db_path)
    conn = get_db(db_path)
    users = conn.execute("SELECT * FROM users").fetchall()
    count = conn.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]
    conn.close()
    assert len(users) == 1
    assert users[0]["password_hash"] != "demo1234"
    assert count == 8


def test_cascade_delete(db_path):
    seed_db(db_path)
    conn = get_db(db_path)
    conn.execute("DELETE FROM users")
    conn.commit()
    assert conn.execute("SELECT COUNT(*) FROM expenses").fetchone()[0] == 0
    conn.close()
