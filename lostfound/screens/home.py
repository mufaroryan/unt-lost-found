"""
Screen 3 — Home.   Owner: Mufaro

Shows: a green header with live stats, quick actions, recent items on
campus, and a map + chart of campus activity.
"""

from datetime import date, datetime, timedelta
from html import escape

import pandas as pd   # comes with Streamlit; used for the map and chart data
import streamlit as st

from .. import db
from ..data import CAMPUS_LOCATIONS, CATEGORIES
from ..state import current_user, go, matches_for, my_reports
from ..ui import GREEN, item_card


def greeting() -> str:
    hour = datetime.now().hour
    if hour < 12:
        return "Good morning,"
    if hour < 17:
        return "Good afternoon,"
    return "Good evening,"


def count_my_matches() -> int:
    active = [r for r in my_reports() if r.status == "Active"]
    return sum(len(matches_for(report)) for report in active)


# @st.fragment(run_every=...) re-runs ONLY this function every 15 seconds,
# so the numbers update by themselves without reloading the whole page.
@st.fragment(run_every="15s")
def live_header() -> None:
    mine = my_reports()
    active = sum(r.status == "Active" for r in mine)
    resolved = sum(r.status == "Resolved" for r in mine)
    match_count = count_my_matches()

    # Pop up a notice if the number of matches went up since last time.
    previous = st.session_state.last_match_count
    if previous is not None and match_count > previous and st.session_state.notify_matches:
        st.toast("New possible match for one of your reports!", icon="🔔")
    st.session_state.last_match_count = match_count

    st.markdown(
        f"""<div class="lf-hero">
              <p>{greeting()}</p>
              <h2>{escape(current_user()['name'])} 👋</h2>
              <div class="lf-stats">
                <div class="lf-stat"><b>{active}</b><span>Active</span></div>
                <div class="lf-stat"><b>{match_count}</b><span>Matches</span></div>
                <div class="lf-stat"><b>{resolved}</b><span>Resolved</span></div>
              </div>
            </div>""",
        unsafe_allow_html=True,
    )


def campus_map(reports) -> None:
    """One dot per active report: red = lost, blue = found."""
    rows = []
    for report in reports:
        if report.location in CAMPUS_LOCATIONS:
            lat, lon = CAMPUS_LOCATIONS[report.location]
            rows.append({"lat": lat, "lon": lon,
                         "color": "#DC2626" if report.kind == "Lost" else "#1D4ED8"})
    if not rows:
        st.caption("No items with a campus location yet.")
        return
    st.map(pd.DataFrame(rows), latitude="lat", longitude="lon", color="color",
           size=18, zoom=15)
    st.caption("🔴 Lost   🔵 Found  ·  pin positions are approximate")


def category_chart(reports) -> None:
    """Bar chart: how many items per category in the last 30 days."""
    cutoff = date.today() - timedelta(days=30)
    counts = {category: 0 for category in CATEGORIES}
    for report in reports:
        if report.when >= cutoff:
            counts[report.category] += 1
    chart_data = pd.DataFrame({"Category": list(counts), "Items": list(counts.values())})
    chart_data = chart_data[chart_data["Items"] > 0]   # hide empty categories
    st.bar_chart(chart_data, x="Category", y="Items", color=GREEN, horizontal=True,
                 height=280)


def render() -> None:
    live_header()

    # Quick actions
    left, right = st.columns(2)
    if left.button("🚨 I lost something", type="primary"):
        go("report_lost")
    if right.button("📦 I found something"):
        go("report_found")

    match_count = count_my_matches()
    if match_count:
        if st.button(f"🔀 You have {match_count} possible match"
                     f"{'es' if match_count != 1 else ''} — review"):
            go("matches")

    # Recent items reported by OTHER students
    email = current_user()["email"]
    active = [r for r in db.all_reports() if r.status == "Active"]
    others = [r for r in active if r.owner != email]
    st.subheader("Recently on campus")
    for report in others[:3]:
        item_card(report, key=f"home-{report.id}")
    if st.button("See all items →"):
        go("browse")

    st.subheader("Campus activity")
    if st.button("🗺️ Open full campus map"):
        go("map")
    map_tab, chart_tab = st.tabs(["🗺️ Map", "📊 By category"])
    with map_tab:
        campus_map(active)
    with chart_tab:
        category_chart(db.all_reports())

