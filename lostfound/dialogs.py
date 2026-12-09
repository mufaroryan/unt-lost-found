"""
dialogs.py — the pop-up windows for claiming an item and reporting a post.

Both came from usability testing:
  - "Anyone could claim an item that isn't theirs"  ->  claim_dialog()
  - "Who removes fake or bad posts?"                  ->  flag_dialog()

@st.dialog turns a function into a pop-up window. Calling the function opens it.
"""

from __future__ import annotations

import streamlit as st

from . import db
from .data import FLAG_REASONS, Report, validate_claim_answer
from .state import current_user, go


@st.dialog("Claim this item")
def claim_dialog(found: Report, lost_report_id: str = "") -> None:
    """Ask for proof of ownership, then save a claim for staff to review.

    The claim does NOT close any report by itself. Lost & Found staff compare
    the answer with the private detail the finder recorded, and approve or
    reject it on the Admin screen.
    """
    st.write(f"To keep items safe, prove that **{found.name}** is yours.")
    answer = st.text_area(
        "Describe something only the owner would know",
        placeholder="e.g. what's on the lock screen, a name or mark inside, what was in it…",
        max_chars=500,
    )
    st.caption("Staff compare your answer with a private detail the finder recorded. "
               "You'll also need your UNT ID at pickup.")
    send, cancel = st.columns(2)
    if send.button("Send claim", type="primary"):
        error = validate_claim_answer(answer) or db.create_claim(
            found.id, current_user()["email"], answer, lost_report_id)
        if error:
            st.error(error)
        else:
            go("confirmation", last_report_id=found.id, show_pickup=True,
               message={"title": "Claim sent!",
                        "text": "Lost & Found staff will check your answer. Track it under "
                                "My Reports → My claims; once it's approved, collect the "
                                "item at the office."})
    if cancel.button("Cancel"):
        st.rerun()


@st.dialog("Report this post")
def flag_dialog(report: Report) -> None:
    """Send a post to staff for review (fake, offensive, private info…)."""
    reason = st.radio("What's wrong with it?", FLAG_REASONS)
    note = st.text_input("Anything else staff should know? (optional)", max_chars=200)
    send, cancel = st.columns(2)
    if send.button("Send report", type="primary"):
        error = db.flag_report(report.id, current_user()["email"], reason, note)
        if error:
            st.warning(error)
        else:
            st.session_state.toast = "Thanks. Staff will review this post."
            st.rerun()
    if cancel.button("Cancel"):
        st.rerun()
