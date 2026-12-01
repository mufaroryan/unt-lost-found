"""
Screen 11 — Settings / Profile.   Owner: whole team
"""

from __future__ import annotations

from html import escape

import streamlit as st

from ..state import current_user, log_out, my_reports
from ..ui import GREEN, page_title


def render() -> None:
    page_title("Profile & Settings")
    user = current_user()
    initials = "".join(word[0] for word in user["name"].split()[:2]).upper() or "U"

    # Profile card
    with st.container(border=True):
        st.markdown(
            f"""<div class="lf-card">
                  <div class="lf-thumb" style="background:{GREEN};color:white;font-weight:700;
                       font-size:22px">{escape(initials)}</div>
                  <div><p class="lf-title">{escape(user['name'])}</p>
                       <p class="lf-meta">{escape(user['email'])}</p>
                       <span class="lf-badge lf-active">Student ✓</span></div>
                </div>""",
            unsafe_allow_html=True,
        )

    mine = my_reports()
    a, b, c = st.columns(3)
    a.metric("Reports", len(mine))
    b.metric("Active", sum(r.status == "Active" for r in mine))
    c.metric("Resolved", sum(r.status == "Resolved" for r in mine))

    st.subheader("Notifications")
    with st.container(border=True):
        # key= links each toggle straight to a value in session_state
        st.toggle("🔔 Possible matches", key="notify_matches",
                  help="Pop-up notice on Home when a new match appears")
        st.toggle("📈 Status updates", key="notify_updates",
                  help="When one of your reports is resolved")

    st.subheader("About")
    with st.container(border=True):
        st.write("ℹ️ **UNT Lost & Found** — CSCE 3444 class project, team Find my")
        st.write("🏢 **Lost & Found office** — Union 368 · Mon–Fri 8AM–5PM")
        st.write("💼 **Student Services** — studentservices@unt.edu")

    if st.button("↪ Log Out"):
        log_out()
