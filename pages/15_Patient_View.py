import streamlit as st

import ui

me = ui.profile("Patients")
pid = me["patient_id"]
ui.title(me["name"])
appts, meds, stays, money = st.tabs(["Appointments", "Prescriptions", "Admissions", "Payments"])

with appts:
    ui.table("SELECT a.appointment_date, CAST(a.time_slot AS CHAR) time, d.name doctor, a.status, a.reason "
             "FROM Appointments a JOIN Doctors d USING (doc_id) WHERE a.patient_id = %s "
             "ORDER BY a.appointment_date DESC", [pid])
    aid = ui.pick("Cancel an upcoming appointment",
                  "SELECT appointment_id id, CONCAT(appointment_date, ' ', time_slot, ', ', name) label "
                  "FROM Appointments JOIN Doctors USING (doc_id) WHERE patient_id = %s "
                  "AND status = 'Scheduled' AND appointment_date > CURDATE()", [pid])
    if st.button("Cancel appointment", disabled=aid is None):
        ui.execute("UPDATE Appointments SET status = 'Cancelled' WHERE appointment_id = %s AND patient_id = %s",
                   [aid, pid], "Appointment cancelled.")

with meds:
    ui.table("SELECT p.prescription_date, d.name doctor, m.med_name, i.dose, i.times_per_day, i.end_date "
             "FROM Prescriptions p JOIN Doctors d USING (doc_id) JOIN Prescription_Item i USING (prescription_id) "
             "JOIN Medications m USING (med_id) WHERE p.patient_id = %s ORDER BY p.prescription_date DESC", [pid])

with stays:
    ui.table("SELECT admission_date, discharge_date, status, reason FROM Admission "
             "WHERE patient_id = %s ORDER BY admission_date DESC", [pid])

with money:
    ui.table("SELECT payment_date, amount, method, status, payment_for FROM Payment "
             "WHERE patient_id = %s ORDER BY payment_date DESC", [pid])
