"""
Screen 10 — Confirmation.   Owner: whole team

Shown after submitting a report, resolving one, or confirming a match.
The title/text come from st.session_state.message (set by the screen
that sent us here).
"""

from __future__ import annotations

import streamlit as st

from .. import db
from ..state import current_user, go, matches_for
from ..ui import detail_rows, info_box, pickup_steps, success_check


def render() -> None:
    # Balloons only once: pop() reads the value AND resets it to False.
    if st.session_state.pop("celebrate", False):
        st.balloons()

    message = st.session_state.message or {"title": "All set!", "text": ""}
    success_check()
    st.markdown(f"<h1 class='lf-center'>{message['title']}</h1>", unsafe_allow_html=True)
    st.markdown(f"<p class='lf-center'>{message['text']}</p>", unsafe_allow_html=True)

    # After a claim: show how pickup works (requested in usability testing).
    if st.session_state.pop("show_pickup", False):
        pickup_steps()

    report = db.get_report(st.session_state.last_report_id)
    if report:
        st.caption("REPORT SUMMARY")
        detail_rows([
            ("Item", report.name),
            ("Type", f"{report.kind} item"),
            ("Location", report.where),
            ("Date", f"{report.when:%B %d, %Y}"),
            ("Report ID", report.id),
        ])
        if report.status == "Active" and report.owner == current_user()["email"]:
            count = len(matches_for(report))
            if count:
                info_box(f"<b>{count} possible match{'es' if count != 1 else ''}</b> found "
                         "already! Take a look.")
                if st.button("🔀 View Possible Matches", type="primary"):
                    go("matches", selected_id=report.id)

    if st.button("View My Reports"):
        go("my_reports")
    if st.button("Back to Home"):
        go("home")
