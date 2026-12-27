import pandas as pd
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


def chart(title, sql, x, y):
    st.subheader(title)
    data = pd.DataFrame(db.run(sql)[0])
    if data.empty:
        st.info("Nothing to show yet.")
    else:
        data[y] = data[y].astype(float)
        st.bar_chart(data, x=x, y=y)


left, right = st.columns(2)
with left:
    chart("Appointments per specialty",
          "SELECT d.specialty, COUNT(*) appointments FROM Appointments a JOIN Doctors d USING (doc_id) "
          "GROUP BY d.specialty", "specialty", "appointments")
with right:
    chart("Monthly revenue after refunds",
          "SELECT DATE_FORMAT(y.payment_date, '%Y-%m') month, "
          "SUM(y.amount - IF(r.status = 'Processed', r.refund_amount, 0)) revenue "
          "FROM Payment y LEFT JOIN Cancellation_Refund r USING (payment_id) "
          "WHERE y.status IN ('Paid', 'Refunded') GROUP BY month ORDER BY month", "month", "revenue")
