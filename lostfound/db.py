"""
db.py — saving and loading data with SQLite.

SQLite is a small database that lives in ONE file (lostfound.db) next to
app.py. It comes with Python, so there's nothing extra to install.

Because data is saved in a file:
  - reports and accounts are still there after you close the browser
  - two people using the app at the same time see each other's reports

Every function here opens the database, does one job, and closes it again.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import date

from .data import Report, new_report_id, sample_reports

# Where the database file lives. Tests change this to a temporary file.
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "lostfound.db")

# A ready-made account so you can demo the app instantly.
DEMO_EMAIL = "demo@my.unt.edu"
DEMO_PASSWORD = "eagle2026"
DEMO_NAME = "Taylor Eagle"


@contextmanager
def connect():
    """Open the database, and save + close it automatically afterwards.

    Use it like this:
        with connect() as conn:
            conn.execute("SELECT ...")
    When the 'with' block ends, changes are saved (commit) and the file is closed.
    row_factory lets us read columns by name, like row["email"].
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


# ─────────────────────────────────────────────────────────────────────────────
# Creating the tables (runs once when the app starts)
# ─────────────────────────────────────────────────────────────────────────────

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    email         TEXT PRIMARY KEY,
    name          TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    salt          TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS reports (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    kind        TEXT NOT NULL,      -- 'Lost' or 'Found'
    category    TEXT NOT NULL,
    description TEXT NOT NULL,
    location    TEXT NOT NULL,
    spot        TEXT DEFAULT '',
    when_date   TEXT NOT NULL,      -- stored as text: '2026-11-30'
    time        TEXT DEFAULT '',
    owner       TEXT NOT NULL,
    status      TEXT DEFAULT 'Active',
    photo       BLOB,               -- the image file's bytes (or NULL)
    lat         REAL,               -- exact pin (or NULL)
    lon         REAL,
    created_at  TEXT DEFAULT CURRENT_TIMESTAMP
);

-- Pairs a user marked as "Not a match", so we stop suggesting them.
CREATE TABLE IF NOT EXISTS hidden_matches (
    user_email TEXT NOT NULL,
    report_id  TEXT NOT NULL,
    other_id   TEXT NOT NULL,
    PRIMARY KEY (user_email, report_id, other_id)
);
"""


def init_db() -> None:
    """Create the tables if needed. On the very first run, add demo data."""
    with connect() as conn:
        conn.executescript(SCHEMA)
        # Databases made by an older version have no lat/lon columns: add them.
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(reports)")}
        for column in ("lat", "lon"):
            if column not in columns:
                conn.execute(f"ALTER TABLE reports ADD COLUMN {column} REAL")
        is_empty = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
    if is_empty:
        create_user(DEMO_NAME, DEMO_EMAIL, DEMO_PASSWORD)
        for report in sample_reports(DEMO_EMAIL):
            add_report(report)


# ─────────────────────────────────────────────────────────────────────────────
# Accounts
# ─────────────────────────────────────────────────────────────────────────────

def hash_password(password: str, salt: str) -> str:
    """Turn a password into a scrambled string we can store safely.

    We never save the real password. To check a login we scramble what the
    person typed the same way and compare. The 'salt' is random text added per
    user so two people with the same password get different hashes.
    """
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 200_000).hex()


def create_user(name: str, email: str, password: str) -> str | None:
    """Save a new account. Returns an error message, or None if it worked."""
    email = email.strip().lower()
    salt = secrets.token_hex(16)
    try:
        with connect() as conn:
            conn.execute("INSERT INTO users VALUES (?, ?, ?, ?)",
                         (email, name.strip(), hash_password(password, salt), salt))
    except sqlite3.IntegrityError:          # the email is already in the table
        return "An account with that email already exists. Try logging in."
    return None


def check_login(email: str, password: str) -> dict | None:
    """Return {'name', 'email'} if the email + password are right, else None."""
    email = email.strip().lower()
    with connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if row is None:
        return None
    typed_hash = hash_password(password, row["salt"])
    if not hmac.compare_digest(typed_hash, row["password_hash"]):   # safe comparison
        return None
    return {"name": row["name"], "email": row["email"]}


# ─────────────────────────────────────────────────────────────────────────────
# Reports
# ─────────────────────────────────────────────────────────────────────────────

def row_to_report(row: sqlite3.Row) -> Report:
    """Convert one database row into a Report object."""
    return Report(
        id=row["id"], name=row["name"], kind=row["kind"], category=row["category"],
        description=row["description"], location=row["location"],
        when=date.fromisoformat(row["when_date"]), spot=row["spot"] or "",
        time=row["time"] or "", owner=row["owner"], status=row["status"],
        photo=row["photo"], lat=row["lat"], lon=row["lon"],
    )


def all_reports() -> list[Report]:
    """Every report, newest first."""
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM reports ORDER BY when_date DESC, created_at DESC").fetchall()
    return [row_to_report(row) for row in rows]


def get_report(report_id: str | None) -> Report | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
    return row_to_report(row) if row else None


def add_report(report: Report) -> Report:
    """Save a new report. Picks a fresh ID if the current one is already taken."""
    with connect() as conn:
        while conn.execute("SELECT 1 FROM reports WHERE id = ?", (report.id,)).fetchone():
            report.id = new_report_id()
        conn.execute(
            """INSERT INTO reports (id, name, kind, category, description, location, spot,
                                    when_date, time, owner, status, photo, lat, lon)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (report.id, report.name, report.kind, report.category, report.description,
             report.location, report.spot, report.when.isoformat(), report.time,
             report.owner, report.status, report.photo, report.lat, report.lon),
        )
    return report


def set_status(report_ids: list[str], status: str) -> None:
    """Mark one or more reports 'Active' or 'Resolved'."""
    with connect() as conn:
        conn.executemany("UPDATE reports SET status = ? WHERE id = ?",
                         [(status, rid) for rid in report_ids])


def delete_report(report_id: str) -> None:
    with connect() as conn:
        conn.execute("DELETE FROM reports WHERE id = ?", (report_id,))


# ─────────────────────────────────────────────────────────────────────────────
# "Not a match" choices
# ─────────────────────────────────────────────────────────────────────────────

def hide_match(user_email: str, report_id: str, other_id: str) -> None:
    with connect() as conn:
        conn.execute("INSERT OR IGNORE INTO hidden_matches VALUES (?, ?, ?)",
                     (user_email, report_id, other_id))


def hidden_matches(user_email: str) -> set[tuple[str, str]]:
    with connect() as conn:
        rows = conn.execute("SELECT report_id, other_id FROM hidden_matches WHERE user_email = ?",
                            (user_email,)).fetchall()
    return {(row["report_id"], row["other_id"]) for row in rows}
