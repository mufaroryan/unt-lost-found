"""
app.py — where the app starts.    Run it with:   streamlit run app.py

Every click reruns this file from top to bottom. Each time it:
  1. sets up the page, styling and session_state
  2. looks at st.session_state.page to decide which screen to draw
  3. calls that screen's render() function
  4. draws the bottom tab bar (only when logged in)
"""

from __future__ import annotations

import streamlit as st

from lostfound.screens import (admin, browse, campus_map, confirmation, create_account, home,
                               item_details, login, matches, my_reports, report, settings)
from lostfound.state import init_state
from lostfound.ui import inject_css, tab_bar

# This must be the first Streamlit command.
st.set_page_config(page_title="UNT Lost & Found", page_icon="📦", layout="centered")
init_state()      # first, so the CSS can read the accessibility settings
inject_css()

# A notice saved by the previous screen (e.g. "Claim approved") pops up once.
if st.session_state.toast:
    st.toast(st.session_state.toast, icon="✅")
    st.session_state.toast = None

# Page name -> the function that draws it.
# "lambda:" makes a tiny function, so report.render("Lost") only runs when chosen.
SCREENS = {
    "home": home.render,
    "report_lost": lambda: report.render("Lost"),
    "report_found": lambda: report.render("Found"),
    "browse": browse.render,
    "item_details": item_details.render,
    "matches": matches.render,
    "my_reports": my_reports.render,
    "confirmation": confirmation.render,
    "settings": settings.render,
    "map": campus_map.render,
    "admin": admin.render,
}

page = st.session_state.page

if st.session_state.user is None:
    # Not logged in: only the Login and Create Account screens are allowed.
    if page == "create_account":
        create_account.render()
    else:
        login.render()
else:
    # Logged in: draw the chosen screen (Home if the name is unknown).
    draw_screen = SCREENS.get(page, home.render)
    draw_screen()
    tab_bar(page)
