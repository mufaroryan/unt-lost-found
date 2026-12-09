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

from .data import Claim, Flag, Report, new_report_id, sample_reports

# Where the database file lives. Tests change this to a temporary file.
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "lostfound.db")

# A ready-made account so you can demo the app instantly.
DEMO_EMAIL = "demo@my.unt.edu"
DEMO_PASSWORD = "eagle2026"
DEMO_NAME = "Taylor Eagle"

# A ready-made STAFF account (role "admin") for the Lost & Found office.
ADMIN_EMAIL = "staff@unt.edu"
ADMIN_PASSWORD = "staff2026"
ADMIN_NAME = "Lost & Found Staff"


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
    salt          TEXT NOT NULL,
    role          TEXT DEFAULT 'student'   -- 'student' or 'admin'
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
    secret      TEXT DEFAULT '',    -- found items: private detail for checking claims
    created_at  TEXT DEFAULT CURRENT_TIMESTAMP
);

-- "This is mine!" claims, checked by staff before an item is handed over.
CREATE TABLE IF NOT EXISTS claims (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    report_id      TEXT NOT NULL,     -- the FOUND report being claimed
    claimer        TEXT NOT NULL,     -- email of the person claiming it
    answer         TEXT NOT NULL,     -- the private detail they described
    lost_report_id TEXT DEFAULT '',   -- their own lost report, if any
    status         TEXT DEFAULT 'Pending',
    created_at     TEXT DEFAULT CURRENT_TIMESTAMP
);

-- "Report this post" complaints, for staff to review.
CREATE TABLE IF NOT EXISTS flags (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    report_id  TEXT NOT NULL,
    reporter   TEXT NOT NULL,
    reason     TEXT NOT NULL,
    note       TEXT DEFAULT '',
    status     TEXT DEFAULT 'Open',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- Pairs a user marked as "Not a match", so we stop suggesting them.
CREATE TABLE IF NOT EXISTS hidden_matches (
    user_email TEXT NOT NULL,
    report_id  TEXT NOT NULL,
    other_id   TEXT NOT NULL,
    PRIMARY KEY (user_email, report_id, other_id)
);
"""


def add_missing_column(conn, table: str, column: str, definition: str) -> None:
    """Upgrade a database made by an older version of the app."""
    columns = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}
    if column not in columns:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def init_db() -> None:
    """Create the tables if needed. On the very first run, add demo data."""
    with connect() as conn:
        conn.executescript(SCHEMA)
        add_missing_column(conn, "reports", "lat", "REAL")
        add_missing_column(conn, "reports", "lon", "REAL")
        add_missing_column(conn, "reports", "secret", "TEXT DEFAULT ''")
        add_missing_column(conn, "users", "role", "TEXT DEFAULT 'student'")
        is_empty = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
        has_admin = conn.execute(
            "SELECT 1 FROM users WHERE role = 'admin'").fetchone() is not None
    if is_empty:
        create_user(DEMO_NAME, DEMO_EMAIL, DEMO_PASSWORD)
        for report in sample_reports(DEMO_EMAIL):
            add_report(report)
    if not has_admin:
        create_user(ADMIN_NAME, ADMIN_EMAIL, ADMIN_PASSWORD, role="admin")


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


def create_user(name: str, email: str, password: str, role: str = "student") -> str | None:
    """Save a new account. Returns an error message, or None if it worked.

    Sign-up always makes 'student' accounts. Only init_db() creates the staff
    ('admin') account, so nobody can make themselves an admin.
    """
    email = email.strip().lower()
    salt = secrets.token_hex(16)
    try:
        with connect() as conn:
            conn.execute(
                "INSERT INTO users (email, name, password_hash, salt, role) VALUES (?, ?, ?, ?, ?)",
                (email, name.strip(), hash_password(password, salt), salt, role))
    except sqlite3.IntegrityError:          # the email is already in the table
        return "An account with that email already exists. Try logging in."
    return None


def check_login(email: str, password: str) -> dict | None:
    """Return {'name', 'email', 'role'} if the email + password are right, else None."""
    email = email.strip().lower()
    with connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if row is None:
        return None
    typed_hash = hash_password(password, row["salt"])
    if not hmac.compare_digest(typed_hash, row["password_hash"]):   # safe comparison
        return None
    return {"name": row["name"], "email": row["email"], "role": row["role"] or "student"}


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
        photo=row["photo"], lat=row["lat"], lon=row["lon"], secret=row["secret"] or "",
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
                                    when_date, time, owner, status, photo, lat, lon, secret)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (report.id, report.name, report.kind, report.category, report.description,
             report.location, report.spot, report.when.isoformat(), report.time,
             report.owner, report.status, report.photo, report.lat, report.lon,
             report.secret),
        )
    return report


def set_status(report_ids: list[str], status: str) -> None:
    """Mark one or more reports 'Active', 'Resolved' or 'Removed'."""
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


# ─────────────────────────────────────────────────────────────────────────────
# Claims ("This is mine!") — checked by staff before pickup
# ─────────────────────────────────────────────────────────────────────────────

def row_to_claim(row: sqlite3.Row) -> Claim:
    return Claim(id=row["id"], report_id=row["report_id"], claimer=row["claimer"],
                 answer=row["answer"], lost_report_id=row["lost_report_id"] or "",
                 status=row["status"], created_at=row["created_at"])


def create_claim(report_id: str, claimer: str, answer: str,
                 lost_report_id: str = "") -> str | None:
    """Save a claim. Returns an error message, or None if it worked."""
    with connect() as conn:
        already = conn.execute(
            "SELECT 1 FROM claims WHERE report_id = ? AND claimer = ? AND status = 'Pending'",
            (report_id, claimer)).fetchone()
        if already:
            return "You already have a claim on this item waiting for staff review."
        conn.execute(
            "INSERT INTO claims (report_id, claimer, answer, lost_report_id) VALUES (?, ?, ?, ?)",
            (report_id, claimer, answer.strip(), lost_report_id))
    return None


def claims(status: str | None = None, claimer: str | None = None,
           report_id: str | None = None) -> list[Claim]:
    """Claims filtered by any of: status, who made them, which report. Newest first."""
    sql, values = "SELECT * FROM claims WHERE 1 = 1", []
    for column, value in (("status", status), ("claimer", claimer), ("report_id", report_id)):
        if value is not None:
            sql += f" AND {column} = ?"
            values.append(value)
    with connect() as conn:
        rows = conn.execute(sql + " ORDER BY id DESC", values).fetchall()
    return [row_to_claim(row) for row in rows]


def decide_claim(claim_id: int, approve: bool) -> None:
    """Staff decision. Approving closes the found report (and the claimer's lost
    report), and rejects any other pending claims on the same item."""
    with connect() as conn:
        row = conn.execute("SELECT * FROM claims WHERE id = ?", (claim_id,)).fetchone()
        if row is None:
            return
        if not approve:
            conn.execute("UPDATE claims SET status = 'Rejected' WHERE id = ?", (claim_id,))
            return
        conn.execute("UPDATE claims SET status = 'Approved' WHERE id = ?", (claim_id,))
        conn.execute("UPDATE claims SET status = 'Rejected' "
                     "WHERE report_id = ? AND id != ? AND status = 'Pending'",
                     (row["report_id"], claim_id))
        conn.execute("UPDATE reports SET status = 'Resolved' WHERE id IN (?, ?)",
                     (row["report_id"], row["lost_report_id"] or ""))


# ─────────────────────────────────────────────────────────────────────────────
# Flags ("Report this post") — reviewed by staff
# ─────────────────────────────────────────────────────────────────────────────

def flag_report(report_id: str, reporter: str, reason: str, note: str = "") -> str | None:
    """Save a complaint about a post. Returns an error message, or None."""
    with connect() as conn:
        already = conn.execute(
            "SELECT 1 FROM flags WHERE report_id = ? AND reporter = ? AND status = 'Open'",
            (report_id, reporter)).fetchone()
        if already:
            return "You've already reported this post. Staff will review it."
        conn.execute("INSERT INTO flags (report_id, reporter, reason, note) VALUES (?, ?, ?, ?)",
                     (report_id, reporter, reason, note.strip()))
    return None


def open_flags() -> list[Flag]:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM flags WHERE status = 'Open' ORDER BY id DESC").fetchall()
    return [Flag(id=r["id"], report_id=r["report_id"], reporter=r["reporter"],
                 reason=r["reason"], note=r["note"] or "", status=r["status"],
                 created_at=r["created_at"]) for r in rows]


def resolve_flags(report_id: str, remove_post: bool) -> None:
    """Staff decision on every open flag for one post: remove the post, or dismiss."""
    with connect() as conn:
        conn.execute("UPDATE flags SET status = ? WHERE report_id = ? AND status = 'Open'",
                     ("Removed" if remove_post else "Dismissed", report_id))
        if remove_post:
            conn.execute("UPDATE reports SET status = 'Removed' WHERE id = ?", (report_id,))
