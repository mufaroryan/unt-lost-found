"""
pin_map.py — a map you can TAP to drop an exact pin.

Streamlit's own st.map can only SHOW points; it can't tell us where someone
tapped. For that we use an add-on called streamlit-folium:

    pip install streamlit-folium

If the add-on isn't installed, nothing breaks: the pin step is skipped and
the app falls back to the building the person picked.
"""

from __future__ import annotations

import streamlit as st

try:                                    # is the add-on installed?
    import folium
    from streamlit_folium import st_folium
    PIN_MAP_AVAILABLE = True
except ImportError:
    PIN_MAP_AVAILABLE = False

UNT_CENTER = (33.2100, -97.1500)        # roughly the middle of the Denton campus


def show_tappable_map(folium_map, key: str):
    """Draw the map and return what was clicked. Works on old and new versions."""
    try:
        return st_folium(folium_map, height=320, use_container_width=True, key=key,
                         returned_objects=["last_clicked"])
    except TypeError:                    # older add-on without use_container_width
        return st_folium(folium_map, height=320, width=420, key=key,
                         returned_objects=["last_clicked"])


def pin_picker(state_key: str) -> tuple[float, float] | None:
    """Show a tappable map and return the dropped pin as (lat, lon), or None.

    The pin is remembered in st.session_state[state_key], because the whole
    page reruns after every tap (see state.py).
    """
    if not PIN_MAP_AVAILABLE:
        st.caption("📍 Exact pins need the map add-on: `pip install streamlit-folium`. "
                   "For now we'll use the building you pick below.")
        return None

    pin = st.session_state.get(state_key)
    folium_map = folium.Map(location=list(pin or UNT_CENTER), zoom_start=17 if pin else 16)
    if pin:
        folium.Marker(list(pin), tooltip="Your pin", icon=folium.Icon(color="green")).add_to(folium_map)

    result = show_tappable_map(folium_map, key=f"{state_key}-map")

    # The map remembers the LAST tap. Only treat it as new if it's different
    # from the current pin and from a pin the person just removed.
    tap = (result or {}).get("last_clicked")
    if tap:
        new_pin = (round(tap["lat"], 6), round(tap["lng"], 6))
        if new_pin != pin and new_pin != st.session_state.get(f"{state_key}-removed"):
            st.session_state[state_key] = new_pin
            st.rerun()                   # redraw so the marker appears

    if pin:
        left, right = st.columns([3, 2])
        left.caption(f"📍 Pin set at {pin[0]:.5f}, {pin[1]:.5f}")
        if right.button("✕ Remove pin", key=f"{state_key}-remove"):
            st.session_state[state_key] = None
            st.session_state[f"{state_key}-removed"] = pin
            st.rerun()
    else:
        st.caption("Tap the map to drop a pin.")
    return pin
