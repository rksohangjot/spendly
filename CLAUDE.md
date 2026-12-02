# Spendly

Flask + SQLite personal expense tracker (amounts in ₹), built as a step-by-step
learning project. Server-rendered Jinja templates, vanilla JS only (no frameworks).

## Commands

Run from the project root (`expense-tracker/`) using the bundled venv:

```
./venv/Scripts/python.exe app.py              # dev server on http://localhost:5001
./venv/Scripts/python.exe -m pytest -q        # run all tests
./venv/Scripts/python.exe -m pytest tests/test_auth.py -q   # one file
```

Set `SECRET_KEY` in the environment for anything beyond local dev (the fallback
in `app.py` is dev-only).

## Layout

- `app.py` — Flask app, routes, `before_request` user loading, `login_required`, `inr` filter
- `database/db.py` — all SQL: `get_db`, `init_db`, `seed_db`, and per-user read helpers
- `templates/` — `base.html` (navbar/footer) plus one template per page
- `static/css/` — `style.css` (global), `landing.css`, `profile.css`; `static/js/main.js`
- `tests/` — pytest suites per feature (`test_db`, `test_register`, `test_auth`, `test_profile`)
- `expense_tracker.db` — SQLite file, created on startup, git-ignored

## Conventions

- **DB access:** every helper takes an optional `path`; routes pass `app.config["DATABASE"]`.
  Tests point that config at a temp file — never at the real database.
- **Per-user data:** every expense query filters on `user_id`. Never return another user's rows.
- **Schema rules live in the DB:** FK with `ON DELETE CASCADE`, `amount > 0`, `category` CHECK
  against `CATEGORIES` in `db.py`. Dates are `YYYY-MM-DD` text.
- **Passwords:** Werkzeug `generate_password_hash` / `check_password_hash`; never store plaintext.
- **Auth:** Flask `session["user_id"]`; `g.user` is loaded per request. Protect pages with
  `@login_required`. Logout is POST-only. Login errors are generic ("Invalid email or password").
- **Money display:** use the `inr` Jinja filter (Indian grouping, `₹1,23,456.00`). Amounts are
  `REAL`, so round at display time.
- **Validation:** do it server-side; HTML `required` is only a convenience.
- **Templates:** extend `base.html`; page-specific CSS goes in the `head` block.

## Progress

Done: 1 database, 2 registration, 3 login/logout, 4 profile.
Still placeholders in `app.py`: add expense (Step 7), edit (Step 8), delete (Step 9).

## Working agreement

One feature per session. Discuss the approach first and wait for the go-ahead before
changing files. After implementing: run tests, summarize and explain the change, then commit
(style `area: description`, e.g. `auth: add login`) and push to `origin/main`. Stage only
files that belong to the step — never `git add .` (keeps `venv/`, the `.db` file and scratch
notes out).
