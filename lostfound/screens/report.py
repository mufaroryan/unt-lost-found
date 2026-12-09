"""
Screens 4 & 5 — Report Lost Item / Report Found Item.   Owner: Mufaro

Both screens use this ONE form. The `kind` argument ("Lost" or "Found")
changes the wording. Flow: fill in -> check -> save to database
-> Confirmation screen.
"""

from __future__ import annotations

from datetime import date

import streamlit as st

from .. import db
from ..data import (CATEGORIES, LOCATIONS, LOST_AND_FOUND_OFFICE, Report, nearest_building, new_report_id,
                    validate_report)
from ..pin_map import pin_picker
from ..state import current_user, go
from ..ui import info_box, page_title

MAX_PHOTO_SIZE = 5 * 1024 * 1024   # 5 MB in bytes


def render(kind: str) -> None:
    page_title(f"Report {kind} Item", back_to="home")

    # Switch between Lost and Found without going back to Home.
    choice = st.segmented_control("What happened?", ["Lost", "Found"], default=kind,
                                  key=f"switch-{kind}")
    if choice and choice != kind:
        go(f"report_{choice.lower()}")

    if kind == "Lost":
        info_box("Give as much detail as you can. The more you add, the better our "
                 "matching works.")
    else:
        info_box("Thanks for helping! Please also drop the item at the Lost &amp; Found "
                 f"office ({LOST_AND_FOUND_OFFICE}), so the owner can pick it up there.")

    # The pin map sits OUTSIDE the form, because each tap must rerun the page.
    st.markdown(f"**📍 Where exactly was it {'lost' if kind == 'Lost' else 'found'}?** (optional)")
    pin = pin_picker("report_pin")

    # If there's a pin, pre-select the building closest to it.
    building_index = LOCATIONS.index(nearest_building(*pin)) if pin else 0

    with st.form(f"report_form_{kind}"):
        name = st.text_input("Item Name", placeholder="e.g., Blue JanSport Backpack",
                             max_chars=100)
        category = st.selectbox("Category", CATEGORIES)
        description = st.text_area("Description", max_chars=1000,
                                   placeholder="Color, brand, stickers, anything that stands out…")

        st.markdown("**Where and when**")
        location = st.selectbox("Building", LOCATIONS, index=building_index)
        spot = st.text_input("Specific spot (optional)", placeholder="e.g., 2nd floor study area")
        left, right = st.columns(2)
        when = left.date_input("Date", value=date.today(), max_value=date.today())
        time = right.text_input("Approx. time", placeholder="2:30 PM")

        photo = st.file_uploader("Photo (optional, up to 5 MB)", type=["png", "jpg", "jpeg"])

        # Found items need a private detail, so staff can check who really owns it.
        secret = ""
        if kind == "Found":
            st.markdown("**🔒 Private detail (only staff see this)**")
            secret = st.text_input(
                "Something only the real owner would know",
                placeholder="e.g. lock-screen photo, name written inside, what's in the pocket",
                max_chars=200,
                help="Don't put this in the public description. Staff compare it with "
                     "what the owner says when they claim the item.")
        submit_pressed = st.form_submit_button("✓ Submit Report", type="primary")

    if not submit_pressed:
        return   # nothing else to do until the button is pressed

    # A pin counts as "where", so 'Other' doesn't also need a typed spot.
    error = validate_report(name, description, location, spot or ("pin" if pin else ""),
                            kind=kind, secret=secret)
    if error is None and photo is not None and photo.size > MAX_PHOTO_SIZE:
        error = "That photo is too big. Please choose one under 5 MB."
    if error:
        st.error(error)
        return

    report = Report(
        id=new_report_id(),
        name=name.strip(),
        kind=kind,
        category=category,
        description=description.strip(),
        location=location,
        spot=spot.strip(),
        when=when,
        time=time.strip(),
        owner=current_user()["email"],
        photo=photo.getvalue() if photo else None,
        lat=pin[0] if pin else None,
        lon=pin[1] if pin else None,
        secret=secret.strip(),
    )
    db.add_report(report)
    st.session_state.report_pin = None      # start fresh next time
    go("confirmation",
       last_report_id=report.id,
       message={"title": "Report Submitted!",
                "text": "Your report is now live. We'll let you know when a possible "
                        "match shows up."})
