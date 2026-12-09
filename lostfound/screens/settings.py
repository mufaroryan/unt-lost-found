"""
Screen 11 — Settings / Profile.   Owner: whole team
"""

from __future__ import annotations

from html import escape

import streamlit as st

from ..data import LOST_AND_FOUND_OFFICE, OFFICE_HOURS
from ..state import current_user, is_admin, log_out, my_reports
from ..ui import GREEN, page_title


def render() -> None:
    page_title("Profile & Settings")
    user = current_user()
    initials = "".join(word[0] for word in user["name"].split()[:2]).upper() or "U"
    role = "Lost &amp; Found staff 🛡️" if is_admin() else "Student ✓"

    # Profile card
    with st.container(border=True):
        st.markdown(
            f"""<div class="lf-card">
                  <div class="lf-thumb" style="background:{GREEN};color:white;font-weight:700;
                       font-size:22px">{escape(initials)}</div>
                  <div><p class="lf-title">{escape(user['name'])}</p>
                       <p class="lf-meta">{escape(user['email'])}</p>
                       <span class="lf-badge lf-active">{role}</span></div>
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

    # Added after usability testers asked about support for people with disabilities.
    st.subheader("Accessibility")
    with st.container(border=True):
        st.toggle("🔠 Larger text", key="large_text",
                  help="Makes text throughout the app about 20% bigger")
        st.toggle("◐ High contrast", key="high_contrast",
                  help="Black text, stronger borders and darker colors")
        st.caption("Every status is written in words, not shown by color alone. Photos "
                   "have descriptions for screen readers, and you can move through the "
                   "app with Tab and Enter.")

    st.subheader("About")
    with st.container(border=True):
        st.write("ℹ️ **UNT Lost & Found** — CSCE 3444 class project, team Find my")
        st.write(f"🏢 **Lost & Found office** — {LOST_AND_FOUND_OFFICE} · {OFFICE_HOURS}")
        st.write("💼 **Student Services** — studentservices@unt.edu")

    if st.button("↪ Log Out"):
        log_out()
