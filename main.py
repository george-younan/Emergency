import hmac

import streamlit as st
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, InvalidHashError

import db

st.set_page_config(page_title="Hospital", page_icon="🏥", layout="wide")


def check_login(username, password):
    """Return the user's role, or None."""
    master = st.secrets.get("auth", {}).get("admin_password")
    if username == "admin" and master and hmac.compare_digest(password.encode(), master.encode()):
        return "Admin"
    rows, _ = db.run("SELECT password_hash, role FROM UserAccount WHERE username = %s", [username])
    if not rows:
        return None
    try:
        PasswordHasher().verify(rows[0]["password_hash"], password)
    except (Argon2Error, InvalidHashError):
        return None
    return rows[0]["role"]


def login():
    st.title("Hospital login")
    with st.form("login"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if st.form_submit_button("Log in"):
            role = check_login(username, password)
            if role:
                st.session_state.role = role
                st.rerun()
            st.error("Wrong username or password.")


role = st.session_state.get("role")
if not role:
    login()
    st.stop()

if st.sidebar.button("Log out"):
    st.session_state.clear()
    st.rerun()

if role != "Admin":
    st.info(f"The {role} view isn't built yet.")
    st.stop()

st.navigation([
    st.Page("pages/1_Dashboard.py", title="Dashboard"),
    st.Page("pages/3_Table_Browser.py", title="Tables"),
    st.Page("pages/10_Admin.py", title="Accounts"),
    st.Page("pages/2_SQL_Console.py", title="SQL console"),
]).run()
