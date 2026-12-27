import uuid
from datetime import date
from pathlib import Path

import streamlit as st

import ui

ui.title("Patients")
find, add, care = st.tabs(["Search and edit", "Register", "History, files, doctors"])
TYPES = ["Non_Urgent", "Urgent"]
COMPANIES = "SELECT company_id id, company_name label FROM Insurance_Company ORDER BY 2"


def form(key, p):
    companies = {None: "No insurance", **{r["id"]: r["label"] for r in ui.rows(COMPANIES)}}
    with st.form(key):
        v = {
            "name": st.text_input("Name", p.get("name", "")).strip(),
            "birth_date": st.date_input("Birth date", p.get("birth_date"), date(1900, 1, 1), date.today()),
            "sex": st.radio("Sex", ["M", "F"], int(p.get("sex") == "F"), horizontal=True),
            "phone_number": st.text_input("Phone", p.get("phone_number") or "") or None,
            "relative_phone": st.text_input("Relative's phone", p.get("relative_phone") or "") or None,
            "company_id": st.selectbox("Insurance", list(companies),
                                       list(companies).index(p.get("company_id")), format_func=companies.get),
            "blood_pressure": st.text_input("Blood pressure (120/80)", p.get("blood_pressure") or "") or None,
            "heart_rate": st.number_input("Heart rate", 20, 300, p.get("heart_rate")),
            "temperature": st.number_input(
                "Temperature °C", 25.0, 45.0,
                float(p["temperature"]) if p.get("temperature") is not None else None, 0.1),
            "pre_checkup_results": st.text_area("Pre-checkup results", p.get("pre_checkup_results") or "") or None,
            "patient_type": st.selectbox("Type", TYPES, TYPES.index(p.get("patient_type", "Non_Urgent"))),
        }
        triage = st.number_input("Triage level (urgent only, 1 = most critical)", 1, 5, p.get("triage_level") or 3)
        notes = st.text_area("Discharge notes (non-urgent only)", p.get("discharge_notes") or "") or None
        sent = st.form_submit_button("Save patient")
    if sent and (not v["name"] or not v["birth_date"]):
        st.error("Enter a name and a birth date.")
        sent = False
    return sent, v, triage, notes


def subtype(cur, pid, kind, triage, notes):
    if kind == "Urgent":
        cur.execute("INSERT INTO Urgent_Patient (patient_id, triage_level) VALUES (%s, %s)", [pid, triage])
    else:
        cur.execute("INSERT INTO Non_Urgent_Patient (patient_id, discharge_notes) VALUES (%s, %s)", [pid, notes])


with find:
    term = f"%{st.text_input('Search by name or phone')}%"
    pid = ui.pick("Patient", "SELECT patient_id id, CONCAT(name, ' (#', patient_id, ')') label FROM Patients "
                  "WHERE name LIKE %s OR phone_number LIKE %s ORDER BY name", [term, term])
    if pid:
        p = ui.rows("SELECT p.*, u.triage_level, n.discharge_notes FROM Patients p "
                    "LEFT JOIN Urgent_Patient u USING (patient_id) "
                    "LEFT JOIN Non_Urgent_Patient n USING (patient_id) WHERE p.patient_id = %s", [pid])[0]
        sent, v, triage, notes = form(f"edit{pid}", p)
        if sent:
            def update(cur):
                # The old subtype row must go before the type can change.
                for t in ("Urgent_Patient", "Non_Urgent_Patient"):
                    cur.execute(f"DELETE FROM {t} WHERE patient_id = %s", [pid])
                sets = ", ".join(f"{c} = %s" for c in v)
                cur.execute(f"UPDATE Patients SET {sets} WHERE patient_id = %s", [*v.values(), pid])
                subtype(cur, pid, v["patient_type"], triage, notes)
            ui.transaction(update)

with add:
    sent, v, triage, notes = form("new", {})
    if sent:
        def insert(cur):
            cur.execute(f"INSERT INTO Patients ({', '.join(v)}) VALUES ({', '.join(['%s'] * len(v))})",
                        list(v.values()))
            subtype(cur, cur.lastrowid, v["patient_type"], triage, notes)
        ui.transaction(insert, f"Registered {v['name']}.")

with care:
    pid = ui.pick("Patient", ui.PATIENTS, key="care")
    if pid:
        st.subheader("Medical history")
        ui.table("SELECT medical_record FROM Patient_Medical_History WHERE patient_id = %s", [pid])
        with st.form("history", clear_on_submit=True):
            record = st.text_area("New history entry").strip()
            if st.form_submit_button("Add entry") and record:
                ui.execute("INSERT INTO Patient_Medical_History (patient_id, medical_record) VALUES (%s, %s)",
                           [pid, record])

        st.subheader("Files")
        for f in ui.rows("SELECT * FROM UploadedFile WHERE patient_id = %s", [pid]):
            path = Path(f["file_path"])
            if path.is_file():
                st.download_button(f["file_name"], path.read_bytes(), f["file_name"], key=f"file{f['file_id']}")
            else:
                st.write(f"{f['file_name']} (not on this computer)")
        with st.form("upload", clear_on_submit=True):
            up = st.file_uploader("File")
            if st.form_submit_button("Upload file") and up:
                path = Path("uploads") / str(pid) / (uuid.uuid4().hex + Path(up.name).suffix)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(up.getvalue())
                ui.execute("INSERT INTO UploadedFile (file_name, file_path, file_type, patient_id) "
                           "VALUES (%s, %s, %s, %s)", [up.name[:255], path.as_posix(), up.type[:50], pid])

        st.subheader("Treating doctors")
        ui.table("SELECT d.name, t.start_date, t.weekly_hours, t.notes FROM Treatment t "
                 "JOIN Doctors d USING (doc_id) WHERE t.patient_id = %s ORDER BY t.start_date DESC", [pid])
        with st.form("treat", clear_on_submit=True):
            doc = ui.pick("Doctor", ui.DOCTORS)
            start = st.date_input("Start date")
            hours = st.number_input("Weekly hours", 0.5, 168.0, 1.0, 0.5)
            notes = st.text_input("Notes") or None
            if st.form_submit_button("Assign doctor"):
                ui.execute("INSERT INTO Treatment VALUES (%s, %s, %s, %s, %s)", [doc, pid, start, hours, notes])
