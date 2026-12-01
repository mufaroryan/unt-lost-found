"""
Screen 2 — Create Account.   Owner: Jakolby King

Flow: fill in the form -> check every field -> save the account in the
      database -> log the new user in -> go to Home.
"""

from __future__ import annotations

import streamlit as st

from .. import db
from ..data import validate_email, validate_name, validate_password
from ..state import go
from ..ui import info_box, page_title


def render() -> None:
    page_title("Create Account", back_to="login")

    with st.form("create_account_form"):
        name = st.text_input("Full Name", placeholder="Taylor Eagle")
        email = st.text_input("UNT Email", placeholder="eagle@my.unt.edu")
        password = st.text_input("Password", type="password", placeholder="At least 8 characters")
        confirm = st.text_input("Confirm Password", type="password")
        create_pressed = st.form_submit_button("✓ Create Account", type="primary")

    info_box("Your UNT email is required to verify your student status and protect "
             "the community.")

    if create_pressed:
        # Check each field. "or" moves on to the next check only if the
        # previous one returned None (no error).
        error = (validate_name(name)
                 or validate_email(email)
                 or validate_password(password, confirm)
                 or db.create_user(name, email, password))
        if error:
            st.error(error)
        else:
            go("home", user=db.check_login(email, password))
