"""
ui.py — the look of the app, plus small building blocks every screen reuses.

Streamlit gives us basic widgets (buttons, text boxes). To make it look like
our Figma design, we:
  1. add CSS (styling rules) once, in inject_css()
  2. draw some parts with HTML via st.markdown(..., unsafe_allow_html=True)

IMPORTANT: whenever we put text a USER typed into HTML, we wrap it in
escape(...). That stops someone typing HTML code into a report and breaking
the page.
"""

from __future__ import annotations

import base64
from html import escape

import pandas as pd
import streamlit as st

from .data import Report
from .state import go

# UNT colors and the grays from the Figma wireframe
GREEN = "#00853E"
GREEN_DARK = "#006B32"
GREEN_LIGHT = "#E8F5EE"
INK = "#1A1C1E"
MUTED = "#5A5F6B"
FAINT = "#8A909E"
BORDER = "#E2E4E8"

CSS = f"""
<style>
/* ---------- Hide Streamlit's own menu, header and footer ---------- */
#MainMenu, footer {{ visibility: hidden; }}
header[data-testid="stHeader"] {{ display: none; }}
[data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stSidebarCollapsedControl"] {{ display: none; }}

/* ---------- Phone-width page ---------- */
.block-container {{ max-width: 460px; padding: 1.25rem 1rem 7rem; }}
h1, h2, h3 {{ color: {INK}; letter-spacing: -0.02em; }}

/* ---------- Buttons and cards ---------- */
.stButton, .stFormSubmitButton {{ width: 100%; }}
.stButton > button, .stFormSubmitButton > button {{
    width: 100%; border-radius: 12px; min-height: 46px; font-weight: 600;
    transition: transform .12s ease; }}
.st-key-back .stButton > button, .st-key-back > button {{ width: auto; min-height: 36px; }}
[data-testid="stImage"] img {{ width: 100%; border-radius: 18px; }}
.stButton > button:active {{ transform: scale(.97); }}
button:focus-visible, input:focus-visible, textarea:focus-visible {{
    outline: 3px solid {GREEN_DARK} !important; outline-offset: 2px; }}
[data-testid="stVerticalBlockBorderWrapper"] {{
    border-radius: 16px; background: white;
    transition: box-shadow .2s ease, transform .2s ease; }}
[data-testid="stVerticalBlockBorderWrapper"]:hover {{
    box-shadow: 0 6px 18px rgba(0,0,0,.08); }}

/* ---------- Animations ---------- */
@keyframes fadeUp {{ from {{ opacity: 0; transform: translateY(10px); }}
                     to   {{ opacity: 1; transform: none; }} }}
@keyframes pop    {{ 0% {{ transform: scale(.4); opacity: 0; }}
                     70% {{ transform: scale(1.1); }} 100% {{ transform: scale(1); opacity: 1; }} }}
@keyframes draw   {{ to {{ stroke-dashoffset: 0; }} }}
@keyframes float  {{ 0%, 100% {{ transform: translateY(0); }} 50% {{ transform: translateY(-6px); }} }}

/* ---------- Our own pieces (class names start with lf- for "lost & found") ---------- */
.lf-eyebrow {{ color: {GREEN}; font-size: 12px; font-weight: 700;
    letter-spacing: .14em; text-transform: uppercase; margin: 0; }}
.lf-logo {{ width: 84px; height: 84px; margin: 8px auto 12px; border-radius: 26px;
    background: {GREEN}; display: grid; place-items: center; font-size: 42px;
    box-shadow: 0 10px 24px rgba(0,133,62,.35); animation: float 3s ease-in-out infinite; }}
.lf-center {{ text-align: center; }}
.lf-hero {{ background: linear-gradient(135deg, {GREEN}, {GREEN_DARK}); color: white;
    border-radius: 22px; padding: 20px; margin-bottom: 14px; animation: fadeUp .4s ease; }}
.lf-hero p {{ margin: 0; color: #d6f0e0; font-size: 14px; }}
.lf-hero h2 {{ color: white; margin: 2px 0 14px; font-size: 26px; padding: 0; }}
.lf-stats {{ display: flex; gap: 10px; }}
.lf-stat {{ flex: 1; background: rgba(255,255,255,.16); border-radius: 12px;
    padding: 8px 4px; text-align: center; }}
.lf-stat b {{ display: block; color: white; font-size: 22px; }}
.lf-stat span {{ color: #d6f0e0; font-size: 12px; }}
.lf-badge {{ display: inline-block; padding: 2px 8px; border-radius: 6px; margin-right: 4px;
    font: 700 11px/1.6 ui-monospace, monospace; text-transform: uppercase; letter-spacing: .04em; }}
.lf-lost {{ background: #FEF2F2; color: #B91C1C; }}
.lf-found {{ background: #EFF6FF; color: #1D4ED8; }}
.lf-active {{ background: {GREEN_LIGHT}; color: {GREEN_DARK}; }}
.lf-resolved {{ background: #F1F2F4; color: {MUTED}; }}
.lf-card {{ display: flex; gap: 12px; align-items: flex-start; animation: fadeUp .3s ease; }}
.lf-thumb {{ width: 56px; height: 56px; border-radius: 14px; background: {GREEN_LIGHT};
    display: grid; place-items: center; font-size: 28px; flex-shrink: 0; overflow: hidden; }}
.lf-thumb img {{ width: 100%; height: 100%; object-fit: cover; }}
.lf-title {{ font-weight: 600; color: {INK}; margin: 0; line-height: 1.3; }}
.lf-meta {{ color: {FAINT}; font-size: 13px; margin: 2px 0 0; }}
.lf-info {{ background: {GREEN_LIGHT}; border-radius: 12px; padding: 10px 14px;
    font-size: 14px; color: {INK}; margin: 6px 0 12px; }}
.lf-photo {{ height: 200px; border-radius: 18px; display: grid; place-items: center;
    background: linear-gradient(135deg, {GREEN_LIGHT}, #cfe9da); font-size: 80px;
    animation: fadeUp .3s ease; }}
.lf-empty {{ text-align: center; padding: 28px 8px; color: {FAINT}; }}
.lf-empty div {{ font-size: 46px; opacity: .6; animation: float 3s ease-in-out infinite; }}
.lf-empty b {{ display: block; color: {MUTED}; margin-top: 6px; }}
.lf-check {{ display: block; margin: 8px auto; animation: pop .5s ease; }}
.lf-check path {{ stroke-dasharray: 60; stroke-dashoffset: 60; animation: draw .5s .35s ease forwards; }}
.lf-footer {{ text-align: center; color: {FAINT}; font-size: 12px; margin-top: 18px; }}

/* ---------- Bottom tab bar (like a phone app) ---------- */
.st-key-tabbar {{ position: fixed; bottom: 0; left: 0; right: 0; z-index: 1000;
    background: white; border-top: 1px solid {BORDER}; padding: 6px 10px 10px;
    box-shadow: 0 -4px 16px rgba(0,0,0,.06); }}
.st-key-tabbar [data-testid="stHorizontalBlock"] {{ max-width: 460px; margin: 0 auto;
    flex-wrap: nowrap !important; gap: 4px; }}
.st-key-tabbar [data-testid="stColumn"], .st-key-tabbar [data-testid="column"] {{
    min-width: 0 !important; width: auto !important; flex: 1 1 0 !important; }}
.st-key-tabbar button {{ min-height: 50px !important; padding: 2px !important; }}
.st-key-tabbar button p {{ font-size: 12px !important; }}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Small building blocks
# ─────────────────────────────────────────────────────────────────────────────

def page_title(title: str, back_to: str | None = None) -> None:
    """Screen title, with a '← Back' button if back_to is given."""
    if back_to and st.button("← Back", key="back"):
        go(back_to)
    st.title(title)


def info_box(html_text: str) -> None:
    """A light-green note. html_text may contain <b>bold</b>."""
    st.markdown(f'<div class="lf-info">{html_text}</div>', unsafe_allow_html=True)


def empty_state(icon: str, title: str, subtitle: str = "") -> None:
    """What to show when a list has nothing in it."""
    st.markdown(f'<div class="lf-empty"><div>{icon}</div><b>{title}</b>{subtitle}</div>',
                unsafe_allow_html=True)


def badges(report: Report, show_status: bool = True) -> str:
    """HTML for the colored LOST/FOUND (and ACTIVE/RESOLVED) labels."""
    html = f'<span class="lf-badge lf-{report.kind.lower()}">{report.kind}</span>'
    if show_status:
        html += f'<span class="lf-badge lf-{report.status.lower()}">{report.status}</span>'
    return html


def photo_url(photo: bytes) -> str:
    """Turn image bytes into a 'data URL' that HTML <img> can show."""
    kind = "png" if photo[:4] == b"\x89PNG" else "jpeg"
    return f"data:image/{kind};base64,{base64.b64encode(photo).decode()}"


def thumbnail(report: Report) -> str:
    """Small square picture: the photo if there is one, otherwise the category emoji."""
    if report.photo:
        return f'<div class="lf-thumb"><img src="{photo_url(report.photo)}" alt=""></div>'
    return f'<div class="lf-thumb">{report.icon}</div>'


def item_card(report: Report, key: str, show_status: bool = False) -> None:
    """The card used in lists (Browse, My Reports, Home). Click it to see details."""
    with st.container(border=True):
        st.markdown(
            f"""<div class="lf-card">
                  {thumbnail(report)}
                  <div>
                    <p class="lf-title">{escape(report.name)}</p>
                    <p class="lf-meta">📍 {escape(report.where)}</p>
                    <p class="lf-meta">📅 {report.when:%b %d} · {escape(report.category)}</p>
                    <div style="margin-top:6px">{badges(report, show_status)}</div>
                  </div>
                </div>""",
            unsafe_allow_html=True,
        )
        if st.button("View details", key=key):
            go("item_details", selected_id=report.id)


LOST_COLOR = "#DC2626"    # red pins
FOUND_COLOR = "#1D4ED8"   # blue pins


def report_map(reports: list[Report], zoom: int = 15) -> bool:
    """Draw reports as dots on a map: red = lost, blue = found.

    Uses each report's exact pin, or its building if it has no pin.
    Returns False (and draws nothing) if none of them has a location.
    """
    rows = []
    for report in reports:
        if report.coords:
            lat, lon = report.coords
            rows.append({"lat": lat, "lon": lon,
                         "color": LOST_COLOR if report.kind == "Lost" else FOUND_COLOR})
    if not rows:
        return False
    st.map(pd.DataFrame(rows), latitude="lat", longitude="lon", color="color",
           size=12 if zoom >= 17 else 18, zoom=zoom)
    return True


def detail_rows(rows: list[tuple[str, str]]) -> None:
    """A white box listing LABEL / value pairs."""
    with st.container(border=True):
        for label, value in rows:
            st.caption(label.upper())
            st.write(value or "—")


def success_check() -> None:
    """Animated green check mark (drawn with SVG + the CSS animations above)."""
    st.markdown(
        f"""<svg class="lf-check" width="96" height="96" viewBox="0 0 96 96">
              <circle cx="48" cy="48" r="46" fill="{GREEN}"/>
              <path d="M28 50 L42 63 L68 35" fill="none" stroke="white"
                    stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>""",
        unsafe_allow_html=True,
    )


# ─────────────────────────────────────────────────────────────────────────────
# Bottom tab bar
# ─────────────────────────────────────────────────────────────────────────────

TABS = [  # (page key, button text)
    ("home", "🏠 Home"),
    ("browse", "🔍 Browse"),
    ("report_lost", "➕ Report"),
    ("my_reports", "📋 Mine"),
    ("settings", "👤 Profile"),
]


def tab_bar(current_page: str) -> None:
    """Five buttons stuck to the bottom of the screen.

    st.container(key="tabbar") gives this block the CSS class 'st-key-tabbar',
    which the CSS above uses to pin it to the bottom.
    """
    with st.container(key="tabbar"):
        columns = st.columns(len(TABS))
        for column, (page, label) in zip(columns, TABS):
            is_current = current_page == page or (page == "report_lost"
                                                  and current_page == "report_found")
            if column.button(label, key=f"tab-{page}",
                             type="primary" if is_current else "secondary"):
                go(page)
