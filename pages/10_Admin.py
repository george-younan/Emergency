import pymysql
import streamlit as st
from argon2 import PasswordHasher

import db

st.title("Accounts")
st.dataframe(db.run("SELECT user_id, username, role, created_at FROM UserAccount ORDER BY user_id")[0],
             hide_index=True)

with st.form("account", clear_on_submit=True):
    st.subheader("Create an account or reset a password")
    username = st.text_input("Username").strip()
    password = st.text_input("New password", type="password")
    role = st.selectbox("Role (new accounts only)", ["Admin", "Doctor", "Nurse", "Patient"])
    if st.form_submit_button("Save"):
        if not username or not password:
            st.error("Enter a username and a password.")
        else:
            try:
                db.run("INSERT INTO UserAccount (username, password_hash, role) VALUES (%s, %s, %s) AS new "
                       "ON DUPLICATE KEY UPDATE password_hash = new.password_hash",
                       [username, PasswordHasher().hash(password), role])
                st.success(f"Saved {username}.")
            except pymysql.MySQLError as error:
                st.error(error.args[-1])
