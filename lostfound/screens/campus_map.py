"""
Screen 12 — Campus Map.   Owner: Mufaro

A big map of every active report (exact pins where people dropped them,
otherwise the building), a Lost/Found filter, and a list of the items at
whichever building you pick.
"""

from __future__ import annotations

import streamlit as st

from .. import db
from ..data import LOCATIONS
from ..ui import empty_state, item_card, page_title, report_map


def render() -> None:
    page_title("Campus Map", back_to="home")

    kind = st.radio("Show", ["All", "Lost", "Found"], horizontal=True)
    reports = [r for r in db.all_reports() if r.is_open]   # active, not expired
    if kind != "All":
        reports = [r for r in reports if r.kind == kind]

    if report_map(reports):
        pinned = sum(r.has_pin for r in reports)
        st.caption(f"🔴 Lost   🔵 Found  ·  {pinned} exact pin{'s' if pinned != 1 else ''}, "
                   "the rest shown at their building")
    else:
        empty_state("🗺️", "No items to show")

    # Pick a building to see what's there
    counts = {building: 0 for building in LOCATIONS}
    for report in reports:
        counts[report.location] = counts.get(report.location, 0) + 1
    building = st.selectbox("Items at…", list(counts),
                            format_func=lambda b: f"{b} ({counts[b]})")
    here = [r for r in reports if r.location == building]
    if not here:
        empty_state("📍", f"Nothing reported at {building}")
    for report in here:
        item_card(report, key=f"map-{report.id}")
