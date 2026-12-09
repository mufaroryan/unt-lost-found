"""
Screen 7 — Item Details.   Owner: Osaivbie Obaje

Shows everything about one report. What buttons appear depends on WHO is
looking:
  - the owner can see matches, mark it resolved, or delete it
  - anyone else can start a claim (found items) or report the post
  - staff (admins) can also resolve or remove any post
"""

from __future__ import annotations

from html import escape

import streamlit as st

from .. import db
from ..dialogs import claim_dialog, flag_dialog
from ..state import current_user, go, is_admin, matches_for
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


@st.dialog("Remove this post?")
def confirm_remove(report) -> None:
    st.write(f"**{report.name}** will be hidden from everyone except its owner and staff.")
    yes, cancel = st.columns(2)
    if yes.button("Remove post", type="primary"):
        db.resolve_flags(report.id, remove_post=True)
        db.set_status([report.id], "Removed")
        st.session_state.toast = "Post removed."
        go("admin")
    if cancel.button("Cancel"):
        st.rerun()


def render() -> None:
    page_title("Item Details", back_to="browse")

    report = db.get_report(st.session_state.selected_id)
    if report is None:
        st.warning("This item no longer exists.")
        return

    email = current_user()["email"]
    is_mine = report.owner == email
    staff = is_admin()

    # Removed posts are hidden from everyone except the owner and staff.
    if report.status == "Removed" and not (is_mine or staff):
        st.warning("This post was removed by Lost & Found staff.")
        return

    # Big picture at the top (the caption doubles as alt text)
    if report.photo:
        st.image(report.photo, caption=f"Photo of {report.name}")
    else:
        st.markdown(f'<div class="lf-photo" role="img" aria-label="{escape(report.category)} '
                    f'icon">{report.icon}</div>', unsafe_allow_html=True)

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

    # The finder's private detail: only the finder and staff ever see it.
    if report.secret and (is_mine or staff):
        st.markdown(f'<div class="lf-private">🔒 <b>Private detail</b> (only you and staff '
                    f'see this): {escape(report.secret)}</div>', unsafe_allow_html=True)

    if report.status == "Removed":
        st.warning("This post was removed by Lost & Found staff.")
    elif report.is_expired():
        info_box("This report expired after 60 days without a match, so it's hidden from "
                 "Browse and matching. Report it again if you're still looking.")
    elif is_mine and report.status == "Active":
        owner_actions(report)
    elif report.status == "Active" and report.kind == "Found":
        claim_section(report, email)
    elif report.status == "Active":
        info_box("<b>Found this?</b> Please turn it in at the Lost &amp; Found office and "
                 f"mention report <b>{report.id}</b>.")
        if st.button("📦 I found this — report it"):
            go("report_found")

    if staff:
        staff_actions(report)
    elif not is_mine and report.status == "Active":
        if st.button("🚩 Report this post"):
            flag_dialog(report)

    if is_mine and st.button("🗑️ Delete report"):
        confirm_delete(report)


def owner_actions(report) -> None:
    """What the person who made the report can do."""
    if report.kind == "Found":
        waiting = len(db.claims(status="Pending", report_id=report.id))
        if waiting:
            info_box(f"<b>{waiting} claim{'s' if waiting != 1 else ''}</b> on this item "
                     "are being checked by Lost &amp; Found staff.")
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


def claim_section(report, email: str) -> None:
    """Someone else's FOUND item: start a claim (checked by staff)."""
    mine = db.claims(claimer=email, report_id=report.id)
    if any(claim.status == "Pending" for claim in mine):
        info_box("⏳ <b>Your claim is waiting for staff review.</b> You'll see the result "
                 "under My Reports → My claims.")
        return
    info_box("<b>Think this is yours?</b> Start a claim. You'll describe a detail only the "
             "owner would know, and staff check it before the item is handed over.")
    if st.button("🙋 This is mine — start a claim", type="primary"):
        claim_dialog(report)


def staff_actions(report) -> None:
    """Extra controls for Lost & Found staff."""
    st.markdown("**🛡️ Staff actions**")
    left, right = st.columns(2)
    if report.status == "Active" and left.button("✓ Mark resolved", key="staff-resolve"):
        db.set_status([report.id], "Resolved")
        st.session_state.toast = "Marked resolved."
        st.rerun()
    if report.status != "Removed" and right.button("🚫 Remove post", key="staff-remove"):
        confirm_remove(report)
