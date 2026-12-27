import streamlit as st

import ui

me = ui.profile("Nurses")
ui.title(f"Nurse {me['name']}")
st.caption(f"{me['shift']} shift")
ops, vitals = st.tabs(["My operations", "Admitted patients"])

with ops:
    ui.table("SELECT o.time_stamp, o.room_code, p.name patient, o.status FROM Assists_In x "
             "JOIN Operations o USING (op_id) JOIN Patients p USING (patient_id) "
             "WHERE x.nurse_id = %s ORDER BY o.time_stamp DESC", [me["nurse_id"]])

with vitals:
    ui.table("SELECT p.name, r.room_code, p.blood_pressure, p.heart_rate, p.temperature FROM Admission a "
             "JOIN Patients p USING (patient_id) LEFT JOIN Room_Reservation r "
             "ON r.admission_id = a.admission_id AND r.status = 'Active' WHERE a.status = 'Active'")
    pid = ui.pick("Patient", "SELECT patient_id id, name label FROM Patients JOIN Admission USING (patient_id) "
                  "WHERE status = 'Active' ORDER BY name")
    if pid:
        p = ui.rows("SELECT * FROM Patients WHERE patient_id = %s", [pid])[0]
        with st.form(f"vitals{pid}"):
            bp = st.text_input("Blood pressure (120/80)", p["blood_pressure"] or "") or None
            hr = st.number_input("Heart rate", 20, 300, p["heart_rate"])
            old = p["temperature"]
            temp = st.number_input("Temperature °C", 25.0, 45.0, None if old is None else float(old), 0.1)
            if st.form_submit_button("Save vitals"):
                ui.execute("UPDATE Patients SET blood_pressure = %s, heart_rate = %s, temperature = %s "
                           "WHERE patient_id = %s", [bp, hr, temp, pid])
