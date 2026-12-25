import streamlit as st

import db

st.title("Dashboard")
counts = {
    "Patients": "SELECT COUNT(*) n FROM Patients",
    "Doctors": "SELECT COUNT(*) n FROM Doctors",
    "Upcoming appointments": "SELECT COUNT(*) n FROM Appointments WHERE status='Scheduled' AND appointment_date >= CURDATE()",
    "Active admissions": "SELECT COUNT(*) n FROM Admission WHERE status='Active'",
}
for column, (label, sql) in zip(st.columns(len(counts)), counts.items()):
    column.metric(label, db.run(sql)[0][0]["n"])

st.subheader("Room occupancy")
st.dataframe(db.run("SELECT * FROM v_room_occupancy ORDER BY room_code")[0], hide_index=True)
