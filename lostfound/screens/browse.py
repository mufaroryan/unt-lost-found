"""
Screen 6 — Browse / Search.   Owner: Osaivbie Obaje

Search box + filters. The actual filtering happens in data.search().
"""

from __future__ import annotations

import streamlit as st

from .. import db
from ..data import CATEGORIES, search
from ..ui import empty_state, item_card, page_title


def render() -> None:
    page_title("Browse Items")

    query = st.text_input("Search", placeholder="🔍 Search by name, place, color…",
                          label_visibility="collapsed")
    with st.expander("Filters"):
        kind = st.radio("Type", ["All", "Lost", "Found"], horizontal=True)
        category = st.selectbox("Category", ["All"] + CATEGORIES)
        show_resolved = st.checkbox("Include resolved items")

    # Removed and expired posts never show here; resolved ones only if asked for.
    reports = [r for r in db.all_reports()
               if r.is_open or (show_resolved and r.status == "Resolved")]
    results = search(reports, query, kind, category)

    st.caption(f"{len(results)} item{'s' if len(results) != 1 else ''} found")
    if not results:
        empty_state("🔎", "No items match your search", "Try different words or filters.")
    for report in results:
        item_card(report, key=f"browse-{report.id}", show_status=show_resolved)
