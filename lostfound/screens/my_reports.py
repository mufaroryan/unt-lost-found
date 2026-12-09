"""
Screen 9 — My Reports.   Owner: Raul Karki

Everything the logged-in user has reported, split into tabs.
"""

from __future__ import annotations

from html import escape

import streamlit as st

from .. import db
from ..state import current_user, go, my_reports
from ..ui import empty_state, item_card, page_title, pickup_steps, status_badge


def render() -> None:
    page_title("My Reports")

    mine = my_reports()
    active = sum(r.status == "Active" for r in mine)
    st.caption(f"{len(mine)} total · {active} active · {len(mine) - active} resolved")

    if st.button("＋ New Report", type="primary"):
        go("report_lost")

    claims = db.claims(claimer=current_user()["email"])
    tab_names = ["All", "Lost", "Found", "Resolved", f"My claims ({len(claims)})"]
    for tab, name in zip(st.tabs(tab_names), tab_names):
        with tab:
            if name.startswith("My claims"):
                show_claims(claims)
                continue
            if name == "All":
                items = mine
            elif name == "Resolved":
                items = [r for r in mine if r.status == "Resolved"]
            else:
                items = [r for r in mine if r.kind == name]

            if not items:
                empty_state("📋", f"No {name.lower()} reports yet")
            for report in items:
                item_card(report, key=f"mine-{name}-{report.id}", show_status=True)


def show_claims(claims) -> None:
    """Claims this person made on found items, and what staff decided."""
    if not claims:
        empty_state("🙋", "No claims yet",
                    "Found your item in Browse or Matches? Press “This is mine!”.")
        return
    for claim in claims:
        item = db.get_report(claim.report_id)
        name = item.name if item else "Removed item"
        with st.container(border=True):
            st.markdown(f"**{escape(name)}** &nbsp; {status_badge(claim.status)}"
                        f"<br><span class='lf-meta'>Claim #{claim.id} · item {claim.report_id}"
                        f"</span>", unsafe_allow_html=True)
            st.caption(f"Your answer: {claim.answer}")
            if claim.status == "Pending":
                st.write("⏳ Lost & Found staff are checking your answer.")
            elif claim.status == "Approved":
                st.write("✅ Approved! Collect your item at the office.")
                pickup_steps()
            else:
                st.write("Staff couldn't confirm this claim. If it really is yours, visit the "
                         "Lost & Found office with your UNT ID.")
            if item and st.button("View item", key=f"claim-{claim.id}"):
                go("item_details", selected_id=item.id)
