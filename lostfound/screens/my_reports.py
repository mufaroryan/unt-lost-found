"""
Screen 9 — My Reports.   Owner: Raul Karki

Everything the logged-in user has reported, split into tabs.
"""

from __future__ import annotations

import streamlit as st

from ..state import go, my_reports
from ..ui import empty_state, item_card, page_title


def render() -> None:
    page_title("My Reports")

    mine = my_reports()
    active = sum(r.status == "Active" for r in mine)
    st.caption(f"{len(mine)} total · {active} active · {len(mine) - active} resolved")

    if st.button("＋ New Report", type="primary"):
        go("report_lost")

    tab_names = ["All", "Lost", "Found", "Resolved"]
    for tab, name in zip(st.tabs(tab_names), tab_names):
        with tab:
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
