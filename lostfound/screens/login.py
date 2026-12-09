"""
Screen 1 — Login.   Owner: Jakolby King

Flow: type email + password -> check them -> save the user in session_state
      -> go to Home.  There's also a one-click demo login for testing.
"""

from __future__ import annotations

import streamlit as st

from .. import db
from ..data import validate_email
from ..state import go


def render() -> None:
    # Logo + title (HTML so we can center it and animate the logo)
    st.markdown(
        """<div class="lf-logo">📦</div>
           <p class="lf-eyebrow lf-center">University of North Texas</p>
           <h1 class="lf-center" style="padding-top:4px">Lost &amp; Found</h1>
           <p class="lf-center" style="color:#5A5F6B">Reconnect students with their belongings.</p>""",
        unsafe_allow_html=True,
    )

    # st.form groups the inputs so the app only reruns when "Log In" is pressed.
    with st.form("login_form"):
        email = st.text_input("UNT Email", placeholder="eagle@my.unt.edu")
        password = st.text_input("Password", type="password")
        log_in_pressed = st.form_submit_button("Log In", type="primary")

    if log_in_pressed:
        error = validate_email(email)
        if error:
            st.error(error)
        else:
            user = db.check_login(email, password)
            if user is None:
                st.error("Wrong email or password.")
            else:
                go("home", user=user)

    if st.button("Create Account"):
        go("create_account")

    # Handy for class testing: log in without typing anything.
    if st.button(f"⚡ Try the demo account ({db.DEMO_EMAIL})"):
        go("home", user=db.check_login(db.DEMO_EMAIL, db.DEMO_PASSWORD))
    if st.button(f"🛡️ Staff demo account ({db.ADMIN_EMAIL})"):
        go("admin", user=db.check_login(db.ADMIN_EMAIL, db.ADMIN_PASSWORD))

    st.markdown('<p class="lf-footer">Class project for CSCE 3444 · not an official UNT service'
                '<br>Help: studentservices@unt.edu</p>', unsafe_allow_html=True)
