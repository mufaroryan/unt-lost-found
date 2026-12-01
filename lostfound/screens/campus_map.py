"""
Screen 12 — Campus Map.

A big map of every active report, a Lost/Found filter, and a list of the
items at whichever building you pick.
"""

import pandas as pd
import streamlit as st

from .. import db
from ..data import CAMPUS_LOCATIONS
from ..ui import empty_state, item_card, page_title


def render() -> None:
    page_title("Campus Map", back_to="home")

    kind = st.radio("Show", ["All", "Lost", "Found"], horizontal=True)
    reports = [r for r in db.all_reports() if r.status == "Active"]
    if kind != "All":
        reports = [r for r in reports if r.kind == kind]

    # One dot per report: red = lost, blue = found
    rows = []
    for report in reports:
        if report.location in CAMPUS_LOCATIONS:
            lat, lon = CAMPUS_LOCATIONS[report.location]
            rows.append({"lat": lat, "lon": lon,
                         "color": "#DC2626" if report.kind == "Lost" else "#1D4ED8"})
    if rows:
        st.map(pd.DataFrame(rows), latitude="lat", longitude="lon",
               color="color", size=20, zoom=15)
        st.caption("🔴 Lost   🔵 Found  ·  pin positions are approximate")
    else:
        empty_state("🗺️", "No items to show")

    # Pick a building to see what's there
    counts = {building: 0 for building in CAMPUS_LOCATIONS}
    for report in reports:
        if report.location in counts:
            counts[report.location] += 1
    building = st.selectbox("Items at…", list(counts),
                            format_func=lambda b: f"{b} ({counts[b]})")
    here = [r for r in reports if r.location == building]
    if not here:
        empty_state("📍", f"Nothing reported at {building}")
    for report in here:
        item_card(report, key=f"map-{report.id}")