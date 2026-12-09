"""
state.py — remembering things between clicks, and moving between screens.

HOW STREAMLIT WORKS (the one idea to understand):
    Every time you click a button or type in a box, Streamlit runs app.py
    again from the top. Normal variables are wiped each time. Anything we
    want to KEEP (who is logged in, which screen we're on) goes in
    st.session_state, which is like a dictionary that survives the reruns.

    Data that must survive even after the browser closes (reports, accounts)
    goes in the database instead (see db.py).
"""

from __future__ import annotations

import streamlit as st

from . import db
from .data import Report, find_matches

# What session_state starts with when someone opens the app.
DEFAULTS = {
    "page": "login",           # which screen to show
    "user": None,              # {"name": ..., "email": ...} once logged in
    "selected_id": None,       # report shown on Item Details / Matches
    "last_report_id": None,    # report shown on the Confirmation screen
    "message": None,           # {"title": ..., "text": ...} for Confirmation
    "celebrate": False,        # show balloons on the next screen?
    "notify_matches": True,    # Settings toggles
    "notify_updates": True,
    "last_match_count": None,  # used to pop up "new match!" notices
    "show_pickup": False,      # show pickup steps on the Confirmation screen?
    "toast": None,             # a short notice to pop up after the next rerun
    "large_text": False,       # Accessibility settings
    "high_contrast": False,
}


@st.cache_resource  # this function only runs ONCE per server start, not every rerun
def setup_database() -> bool:
    db.init_db()
    return True


def init_state() -> None:
    """Called at the top of app.py on every rerun."""
    setup_database()
    for key, value in DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = value
    # Streamlit forgets a toggle's value when you leave the screen it's on.
    # Copying the value back into session_state each run makes it stick.
    for key in ("notify_matches", "notify_updates", "large_text", "high_contrast"):
        st.session_state[key] = st.session_state[key]


def go(page: str, **values) -> None:
    """Switch to another screen.

    Example:  go("item_details", selected_id="UNT-10001")
    Any extra values are saved in session_state first, then the app reruns
    and app.py shows the new page.
    """
    for key, value in values.items():
        st.session_state[key] = value
    st.session_state.page = page
    st.rerun()


def current_user() -> dict:
    return st.session_state.user


def is_admin() -> bool:
    """True for the Lost & Found staff account."""
    user = current_user()
    return bool(user) and user.get("role") == "admin"


def open_reports() -> list[Report]:
    """Reports anyone can see in Browse and maps: active and not expired."""
    return [report for report in db.all_reports() if report.is_open]


def my_reports() -> list[Report]:
    email = current_user()["email"]
    return [report for report in db.all_reports() if report.owner == email]


def matches_for(report: Report) -> list[tuple[Report, int]]:
    """Possible matches for a report, skipping ones this user said 'Not a match' to."""
    hidden = db.hidden_matches(current_user()["email"])
    return find_matches(report, db.all_reports(), hidden)


def log_out() -> None:
    st.session_state.clear()   # forget everything about this visit
    st.rerun()
