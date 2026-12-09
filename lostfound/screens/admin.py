"""
Screen 13 — Admin Dashboard (Lost & Found staff only).

Added after usability testing, when testers asked "who controls the app?"
and "what stops someone claiming an item that isn't theirs?".

Staff can:
  1. Claims   — compare each claim's answer with the finder's private detail,
                then approve (both reports close) or reject.
  2. Reported — posts students flagged; remove the post or dismiss the report.
  3. All posts — search every report, including resolved, expired and removed ones.

Only accounts with role "admin" can open this screen (see state.is_admin).
"""

from __future__ import annotations

from html import escape

import streamlit as st

from .. import db
from ..state import go, is_admin
from ..ui import badges, empty_state, page_title, thumbnail


def render() -> None:
    page_title("Admin Dashboard", subtitle="Lost & Found staff tools")
    if not is_admin():
        st.error("This screen is for Lost & Found staff only.")
        return

    pending = db.claims(status="Pending")
    flags = db.open_flags()
    reports = db.all_reports()

    a, b = st.columns(2)
    a.metric("Claims to check", len(pending))
    b.metric("Reported posts", len({f.report_id for f in flags}))
    c, d = st.columns(2)
    c.metric("Open posts", sum(r.is_open for r in reports))
    d.metric("Returned", sum(r.status == "Resolved" for r in reports))

    claims_tab, flags_tab, all_tab = st.tabs(
        [f"Claims ({len(pending)})", f"Reported ({len(flags)})", "All posts"])
    with claims_tab:
        show_claims(pending)
    with flags_tab:
        show_flags(flags)
    with all_tab:
        show_all(reports)


def show_claims(pending) -> None:
    """Each claim beside the finder's private detail, so staff can compare."""
    if not pending:
        empty_state("✅", "No claims waiting")
        return
    for claim in pending:
        item = db.get_report(claim.report_id)
        if item is None:
            continue
        with st.container(border=True):
            st.markdown(f"""<div class="lf-card">{thumbnail(item)}<div>
                <p class="lf-title">{escape(item.name)}</p>
                <p class="lf-meta">Claim #{claim.id} by {escape(claim.claimer)}</p>
                <p class="lf-meta">Item {item.id} · found at {escape(item.where)}</p>
                </div></div>""", unsafe_allow_html=True)
            left, right = st.columns(2)
            left.caption("🔒 FINDER'S PRIVATE DETAIL")
            left.write(item.secret or "— (none recorded: compare with the photo and description)")
            right.caption("🙋 CLAIMER'S ANSWER")
            right.write(claim.answer)
            st.caption("Check the claimer's UNT ID at pickup before handing the item over.")
            approve, reject = st.columns(2)
            if approve.button("✓ Approve", key=f"approve-{claim.id}", type="primary"):
                db.decide_claim(claim.id, approve=True)
                st.session_state.toast = f"Claim #{claim.id} approved. Both reports are closed."
                st.rerun()
            if reject.button("✕ Reject", key=f"reject-{claim.id}"):
                db.decide_claim(claim.id, approve=False)
                st.session_state.toast = f"Claim #{claim.id} rejected."
                st.rerun()


def show_flags(flags) -> None:
    """Posts students reported, grouped by post."""
    if not flags:
        empty_state("🚩", "No reported posts")
        return
    by_post = {}
    for flag in flags:
        by_post.setdefault(flag.report_id, []).append(flag)
    for report_id, post_flags in by_post.items():
        item = db.get_report(report_id)
        if item is None:
            continue
        with st.container(border=True):
            st.markdown(f"""<div class="lf-card">{thumbnail(item)}<div>
                <p class="lf-title">{escape(item.name)}</p>
                <p class="lf-meta">{escape(item.description)}</p>
                <div>{badges(item)}</div></div></div>""", unsafe_allow_html=True)
            for flag in post_flags:
                note = f" — “{flag.note}”" if flag.note else ""
                st.caption(f"🚩 {flag.reason}{note} · reported by {flag.reporter}")
            remove, dismiss = st.columns(2)
            if remove.button("🚫 Remove post", key=f"remove-{report_id}", type="primary"):
                db.resolve_flags(report_id, remove_post=True)
                st.session_state.toast = "Post removed."
                st.rerun()
            if dismiss.button("Keep post", key=f"dismiss-{report_id}"):
                db.resolve_flags(report_id, remove_post=False)
                st.session_state.toast = "Report dismissed; the post stays up."
                st.rerun()


def show_all(reports) -> None:
    """Every report, with a search box and a status filter."""
    query = st.text_input("Search all posts", placeholder="Name, place, owner…",
                          key="admin-search").strip().lower()
    status = st.selectbox("Status", ["All", "Active", "Expired", "Resolved", "Removed"],
                          key="admin-status")
    shown = 0
    for item in reports:
        label = "Expired" if item.is_expired() else item.status
        if status != "All" and label != status:
            continue
        if query and query not in f"{item.name} {item.where} {item.owner}".lower():
            continue
        shown += 1
        with st.container(border=True):
            st.markdown(f"""<div class="lf-card">{thumbnail(item)}<div>
                <p class="lf-title">{escape(item.name)}</p>
                <p class="lf-meta">{item.id} · {escape(item.owner)} · {item.when:%b %d}</p>
                <div>{badges(item)}</div></div></div>""", unsafe_allow_html=True)
            if st.button("Open", key=f"admin-open-{item.id}"):
                go("item_details", selected_id=item.id)
    if shown == 0:
        empty_state("🔎", "No posts match")
