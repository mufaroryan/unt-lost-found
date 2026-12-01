"""
Screen 7 — Item Details.   Owner: Osaivbie Obaje

Shows everything about one report. What buttons appear depends on WHO is
looking:
  - the owner can see matches, mark it resolved, or delete it
  - anyone else gets instructions for claiming / returning the item
"""

from __future__ import annotations

from html import escape

import streamlit as st

from .. import db
from ..state import current_user, go, matches_for
from ..ui import badges, detail_rows, info_box, page_title, report_map


# @st.dialog turns a function into a pop-up window. Calling the function opens it.
@st.dialog("Mark as resolved?")
def confirm_resolve(report) -> None:
    st.write(f"This closes **{report.name}**. It will stop appearing in searches and matches.")
    yes, cancel = st.columns(2)
    if yes.button("Yes, resolve it", type="primary"):
        db.set_status([report.id], "Resolved")
        go("confirmation", last_report_id=report.id, celebrate=True,
           message={"title": "Report Resolved", "text": "Glad it worked out! 🎉"})
    if cancel.button("Cancel"):
        st.rerun()   # closes the pop-up


@st.dialog("Delete this report?")
def confirm_delete(report) -> None:
    st.write(f"**{report.name}** will be removed for good. This can't be undone.")
    yes, cancel = st.columns(2)
    if yes.button("Delete", type="primary"):
        db.delete_report(report.id)
        st.toast("Report deleted", icon="🗑️")
        go("my_reports")
    if cancel.button("Cancel"):
        st.rerun()


def render() -> None:
    page_title("Item Details", back_to="browse")

    report = db.get_report(st.session_state.selected_id)
    if report is None:
        st.warning("This item no longer exists.")
        return

    # Big picture at the top
    if report.photo:
        st.image(report.photo)
    else:
        st.markdown(f'<div class="lf-photo">{report.icon}</div>', unsafe_allow_html=True)

    is_mine = report.owner == current_user()["email"]
    st.subheader(report.name)
    st.markdown(badges(report), unsafe_allow_html=True)
    st.caption(f"Reported by {'you' if is_mine else escape(report.owner)} · {report.id}")

    detail_rows([
        ("Category", report.category),
        ("Description", report.description),
        ("Location", report.where),
        ("Date", f"{report.when:%B %d, %Y}"),
        ("Approximate time", report.time),
    ])

    # Where it was: the exact pin if the reporter dropped one, else the building.
    if report_map([report], zoom=17):
        st.caption("📍 Exact spot pinned by the reporter" if report.has_pin
                   else "📍 Building location (no exact pin)")

    if is_mine and report.status == "Active":
        matches = matches_for(report)
        if matches:
            count = len(matches)
            info_box(f"<b>{count} possible match{'es' if count != 1 else ''}</b> found, based "
                     "on category, location and date.")
            if st.button("🔀 View Possible Matches", type="primary"):
                go("matches", selected_id=report.id)
        else:
            info_box("No matches yet. We'll keep checking as new reports come in.")
        if st.button("✓ Mark as resolved"):
            confirm_resolve(report)

    elif not is_mine and report.status == "Active":
        if report.kind == "Found":
            info_box("<b>Think this is yours?</b> Visit the Lost &amp; Found office (Union 368, "
                     "Mon–Fri 8AM–5PM) with your UNT ID and mention report "
                     f"<b>{report.id}</b>.")
        else:
            info_box("<b>Found this?</b> Please turn it in at the Lost &amp; Found office "
                     f"(Union 368) and mention report <b>{report.id}</b>.")
            if st.button("📦 I found this — report it"):
                go("report_found")

    if is_mine and st.button("🗑️ Delete report"):
        confirm_delete(report)
