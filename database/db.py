import os
import sqlite3

from werkzeug.security import generate_password_hash

DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "expense_tracker.db",
)

CATEGORIES = [
    "Food",
    "Transport",
    "Bills",
    "Health",
    "Entertainment",
    "Shopping",
    "Other",
]


def get_db(path=None):
    """Return a SQLite connection with named-column rows and FK enforcement."""
    conn = sqlite3.connect(path or DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(path=None):
    """Create all tables if they do not already exist."""
    categories_sql = ", ".join(f"'{c}'" for c in CATEGORIES)
    conn = get_db(path)
    try:
        conn.executescript(
            f"""
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                name          TEXT NOT NULL,
                email         TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS expenses (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL
                            REFERENCES users(id) ON DELETE CASCADE,
                amount      REAL NOT NULL CHECK (amount > 0),
                category    TEXT NOT NULL CHECK (category IN ({categories_sql})),
                date        TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE INDEX IF NOT EXISTS idx_expenses_user_date
                ON expenses (user_id, date);
            """
        )
        conn.commit()
    finally:
        conn.close()


def seed_db(path=None):
    """Insert sample development data. Does nothing if users already exist."""
    conn = get_db(path)
    try:
        if conn.execute("SELECT 1 FROM users LIMIT 1").fetchone():
            return

        cur = conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (
                "Demo User",
                "demo@spendly.com",
                generate_password_hash("demo1234"),
            ),
        )
        user_id = cur.lastrowid

        expenses = [
            (user_id, 1200.00, "Bills", "2026-03-01", "Electricity bill"),
            (user_id, 350.50, "Food", "2026-03-03", "Groceries"),
            (user_id, 120.00, "Transport", "2026-03-04", "Metro card recharge"),
            (user_id, 800.00, "Health", "2026-03-06", "Pharmacy"),
            (user_id, 499.00, "Entertainment", "2026-03-08", "Movie night"),
            (user_id, 2200.00, "Shopping", "2026-03-10", "Shoes"),
            (user_id, 180.00, "Food", "2026-03-12", "Lunch with friends"),
            (user_id, 60.00, "Other", "2026-03-14", "Stationery"),
        ]
        conn.executemany(
            "INSERT INTO expenses (user_id, amount, category, date, description)"
            " VALUES (?, ?, ?, ?, ?)",
            expenses,
        )
        conn.commit()
    finally:
        conn.close()


# ------------------------------------------------------------------ #
# Read helpers (all scoped to one user)                               #
# ------------------------------------------------------------------ #

def get_user_stats(user_id, month, path=None):
    """Return overall total, expense count and total for `month` ('YYYY-MM')."""
    conn = get_db(path)
    try:
        row = conn.execute(
            """
            SELECT COALESCE(SUM(amount), 0)                              AS total,
                   COUNT(*)                                              AS count,
                   COALESCE(SUM(CASE WHEN substr(date, 1, 7) = ?
                                     THEN amount END), 0)                AS month_total
            FROM expenses WHERE user_id = ?
            """,
            (month, user_id),
        ).fetchone()
        return dict(row)
    finally:
        conn.close()


def get_category_totals(user_id, path=None):
    """Return [{'category', 'total'}] sorted by total, highest first."""
    conn = get_db(path)
    try:
        rows = conn.execute(
            """
            SELECT category, SUM(amount) AS total
            FROM expenses WHERE user_id = ?
            GROUP BY category ORDER BY total DESC, category
            """,
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_recent_expenses(user_id, limit=10, path=None):
    """Return the user's latest expenses, newest first."""
    conn = get_db(path)
    try:
        rows = conn.execute(
            """
            SELECT id, amount, category, date, description
            FROM expenses WHERE user_id = ?
            ORDER BY date DESC, id DESC LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
