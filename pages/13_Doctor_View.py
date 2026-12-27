import streamlit as st

import ui

me = ui.profile("Doctors")
doc = me["doc_id"]
ui.title(f"Dr. {me['name']}")
appts, ops, patients = st.tabs(["Appointments", "Operations", "My patients"])

with appts:
    ui.table("SELECT a.appointment_date, CAST(a.time_slot AS CHAR) time, p.name patient, a.reason "
             "FROM Appointments a JOIN Patients p USING (patient_id) WHERE a.doc_id = %s "
             "AND a.status = 'Scheduled' ORDER BY a.appointment_date, a.time_slot", [doc])
    aid = ui.pick("Close an appointment",
                  "SELECT appointment_id id, CONCAT(appointment_date, ' ', time_slot, ', ', name) label "
                  "FROM Appointments JOIN Patients USING (patient_id) WHERE doc_id = %s "
                  "AND status = 'Scheduled' AND appointment_date <= CURDATE()", [doc])
    status = st.radio("Result", ["Completed", "No_Show"], horizontal=True)
    if st.button("Save result", disabled=aid is None):
        ui.execute("UPDATE Appointments SET status = %s WHERE appointment_id = %s AND doc_id = %s",
                   [status, aid, doc])

with ops:
    ui.table("SELECT o.time_stamp, o.room_code, p.name patient, o.status FROM Performs x "
             "JOIN Operations o USING (op_id) JOIN Patients p USING (patient_id) "
             "WHERE x.doc_id = %s ORDER BY o.time_stamp DESC", [doc])

with patients:
    pid = ui.pick("Patient", "SELECT patient_id id, name label FROM Patients WHERE patient_id IN "
                  "(SELECT patient_id FROM Treatment WHERE doc_id = %s UNION "
                  "SELECT patient_id FROM Appointments WHERE doc_id = %s) ORDER BY name", [doc, doc])
    if pid:
        ui.table("SELECT birth_date, sex, blood_pressure, heart_rate, temperature, pre_checkup_results "
                 "FROM Patients WHERE patient_id = %s", [pid])
        ui.table("SELECT medical_record FROM Patient_Medical_History WHERE patient_id = %s", [pid])
        with st.form("note", clear_on_submit=True):
            record = st.text_area("New history entry").strip()
            if st.form_submit_button("Add entry") and record:
                ui.execute("INSERT INTO Patient_Medical_History (patient_id, medical_record) VALUES (%s, %s)",
                           [pid, record])
