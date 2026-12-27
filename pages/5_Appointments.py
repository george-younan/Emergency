from datetime import date

import streamlit as st

import ui

ui.title("Appointments")
view, book, manage = st.tabs(["Schedule", "Book", "Update status"])
HOURS = {"Morning": range(8, 16), "Evening": range(16, 24), "Night": range(0, 8)}
LIST = ("SELECT a.appointment_id, a.appointment_date, CAST(a.time_slot AS CHAR) time, p.name patient, "
        "d.name doctor, a.status, a.reason FROM Appointments a "
        "JOIN Patients p USING (patient_id) JOIN Doctors d USING (doc_id) ")

with view:
    day = st.date_input("Date", date.today())
    ui.table(LIST + "WHERE a.appointment_date = %s ORDER BY a.time_slot", [day])

with book:
    pid = ui.pick("Patient", ui.PATIENTS)
    doc = ui.pick("Doctor", ui.DOCTORS)
    day = st.date_input("Appointment date", date.today(), min_value=date.today())
    if pid and doc:
        shift = ui.rows("SELECT shift FROM Doctors WHERE doc_id = %s", [doc])[0]["shift"]
        taken = {r["t"] for r in ui.rows(
            "SELECT CAST(live_slot AS CHAR) t FROM Appointments WHERE appointment_date = %s "
            "AND (doc_id = %s OR patient_id = %s) AND live_slot IS NOT NULL", [day, doc, pid])}
        slots = [f"{h:02}:{m:02}:00" for h in HOURS[shift] for m in (0, 30)]
        slot = st.selectbox("Free time slot", [s for s in slots if s not in taken], format_func=lambda s: s[:5])
        reason = st.text_input("Reason") or None
        if st.button("Book appointment", type="primary", disabled=slot is None):
            ui.execute("INSERT INTO Appointments (appointment_date, time_slot, reason, patient_id, doc_id) "
                       "VALUES (%s, %s, %s, %s, %s)", [day, slot, reason, pid, doc], "Appointment booked.")

with manage:
    aid = ui.pick("Scheduled appointment",
                  "SELECT appointment_id id, CONCAT(appointment_date, ' ', time_slot, ', ', p.name, ' with ', d.name) "
                  "label FROM Appointments a JOIN Patients p USING (patient_id) JOIN Doctors d USING (doc_id) "
                  "WHERE a.status = 'Scheduled' ORDER BY appointment_date, time_slot")
    status = st.radio("New status", ["Completed", "Cancelled", "No_Show"], horizontal=True)
    if st.button("Update status", disabled=aid is None):
        future = ui.rows("SELECT appointment_date > CURDATE() f FROM Appointments WHERE appointment_id = %s", [aid])[0]["f"]
        if future and status != "Cancelled":
            st.error("A future appointment can only be cancelled.")
        else:
            ui.execute("UPDATE Appointments SET status = %s WHERE appointment_id = %s", [status, aid])
