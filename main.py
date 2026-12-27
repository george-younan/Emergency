import hmac

import streamlit as st
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, InvalidHashError

import db

st.set_page_config(page_title="Hospital", page_icon="🏥", layout="wide")


def check_login(username, password):
    """Return (role, user_id), or None. The master admin has no user_id."""
    master = st.secrets.get("auth", {}).get("admin_password")
    if username == "admin" and master and hmac.compare_digest(password.encode(), master.encode()):
        return "Admin", None
    rows, _ = db.run("SELECT user_id, password_hash, role FROM UserAccount WHERE username = %s", [username])
    if not rows:
        return None
    try:
        PasswordHasher().verify(rows[0]["password_hash"], password)
    except (Argon2Error, InvalidHashError):
        return None
    return rows[0]["role"], rows[0]["user_id"]


def login():
    st.title("Hospital login")
    with st.form("login"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if st.form_submit_button("Log in"):
            account = check_login(username, password)
            if account:
                st.session_state.role, st.session_state.user_id = account
                st.rerun()
            st.error("Wrong username or password.")


def page(file, title):
    return st.Page(f"pages/{file}.py", title=title)


role = st.session_state.get("role")
if not role:
    st.navigation([st.Page(login, title="Log in")], position="hidden").run()
    st.stop()

if st.sidebar.button("Log out"):
    st.session_state.clear()
    st.rerun()

menus = {
    "Admin": [page("1_Dashboard", "Dashboard"), page("4_Patients", "Patients"),
              page("5_Appointments", "Appointments"), page("6_Admissions_Rooms", "Admissions and rooms"),
              page("7_Operations", "Operations"), page("8_Prescriptions", "Prescriptions"),
              page("9_Billing", "Billing"), page("11_Staff", "Staff"),
              page("12_Contact_Requests", "Contact requests"), page("3_Table_Browser", "Tables"),
              page("10_Admin", "Accounts"), page("2_SQL_Console", "SQL console")],
    "Doctor": [page("13_Doctor_View", "My work")],
    "Nurse": [page("14_Nurse_View", "My work")],
    "Patient": [page("15_Patient_View", "My records")],
}
st.navigation(menus[role]).run()
