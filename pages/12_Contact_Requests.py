import streamlit as st

import ui

ui.title("Contact requests")
STATUSES = ["New", "In_Progress", "Resolved"]
ui.table("SELECT c.request_id, c.created_at, c.sender_name, c.email, c.phone, c.message, c.status, "
         "u.username handled_by FROM ContactRequest c LEFT JOIN UserAccount u ON u.user_id = c.handled_by "
         "ORDER BY c.created_at DESC")

st.subheader("Handle a request")
rid = ui.pick("Request", "SELECT request_id id, CONCAT('#', request_id, ', ', sender_name, ' (', status, ')') "
              "label FROM ContactRequest WHERE status <> 'Resolved' ORDER BY created_at")
admins = {r["user_id"]: r["username"] for r in ui.rows("SELECT * FROM UserAccount WHERE role = 'Admin'")}
me = st.session_state.get("user_id")
handler = st.selectbox("Handled by", list(admins), list(admins).index(me) if me in admins else 0,
                       format_func=admins.get)
status = st.radio("Status", STATUSES[1:], horizontal=True)
if st.button("Update request", disabled=not (rid and handler)):
    ui.execute("UPDATE ContactRequest SET status = %s, handled_by = %s WHERE request_id = %s",
               [status, handler, rid])

with st.form("request", clear_on_submit=True):
    st.subheader("Log a new request")
    name = st.text_input("Sender name").strip()
    email = st.text_input("Email") or None
    phone = st.text_input("Phone") or None
    message = st.text_area("Message").strip()
    if st.form_submit_button("Log request"):
        if name and message and (email or phone):
            ui.execute("INSERT INTO ContactRequest (sender_name, email, phone, message) VALUES (%s, %s, %s, %s)",
                       [name, email, phone, message])
        else:
            st.error("Enter a name, a message, and an email or phone.")
