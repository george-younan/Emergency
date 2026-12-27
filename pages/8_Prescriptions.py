from datetime import date

import pandas as pd
import streamlit as st

import ui

ui.title("Prescriptions")
view, new, meds = st.tabs(["History", "Write", "Medications"])

with view:
    pid = ui.pick("Patient", ui.PATIENTS)
    ui.table("SELECT p.prescription_id, p.prescription_date, d.name doctor, m.med_name, i.dose, "
             "i.times_per_day, i.start_date, i.end_date FROM Prescriptions p JOIN Doctors d USING (doc_id) "
             "JOIN Prescription_Item i USING (prescription_id) JOIN Medications m USING (med_id) "
             "WHERE p.patient_id = %s ORDER BY p.prescription_date DESC", [pid])

with new:
    pid = ui.pick("Patient", ui.PATIENTS, key="rx_patient")
    doc = ui.pick("Doctor", ui.DOCTORS)
    ids = {r["med_name"]: r["med_id"] for r in ui.rows("SELECT * FROM Medications ORDER BY med_name")}
    version = st.session_state.get("rx_version", 0)
    empty = pd.DataFrame({"Medication": pd.Series(dtype="str"), "Dose": pd.Series(dtype="str"),
                          "Times a day": pd.Series(dtype="int"), "Days": pd.Series(dtype="int")})
    items = st.data_editor(empty, num_rows="dynamic", hide_index=True, key=f"rx{version}", column_config={
        "Medication": st.column_config.SelectboxColumn(options=list(ids), required=True),
        "Dose": st.column_config.TextColumn(required=True, max_chars=50),
        "Times a day": st.column_config.NumberColumn(min_value=1, max_value=24, step=1, required=True),
        "Days": st.column_config.NumberColumn(min_value=1, max_value=365, step=1, required=True)})
    if st.button("Save prescription", type="primary", disabled=not (pid and doc)):
        if items.empty or items.isna().any().any():
            st.error("Add at least one medication and fill in every cell.")
        else:
            def create(cur):
                cur.execute("INSERT INTO Prescriptions (prescription_date, patient_id, doc_id) "
                            "VALUES (%s, %s, %s)", [date.today(), pid, doc])
                rx = cur.lastrowid
                for name, dose, times, days in items.itertuples(index=False):
                    cur.execute("INSERT INTO Prescription_Item VALUES (%s, %s, %s, %s, CURDATE(), "
                                "CURDATE() + INTERVAL %s DAY)", [rx, ids[name], dose, int(times), int(days) - 1])
                st.session_state.rx_version = version + 1
            ui.transaction(create, "Prescription saved.")

with meds:
    ui.table("SELECT * FROM Medications ORDER BY med_name")
    with st.form("med", clear_on_submit=True):
        name = st.text_input("Medication name").strip()
        description = st.text_area("Description") or None
        if st.form_submit_button("Add medication") and name:
            ui.execute("INSERT INTO Medications (med_name, description) VALUES (%s, %s)", [name, description])
