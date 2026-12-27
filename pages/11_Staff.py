from datetime import date

import streamlit as st

import ui

ui.title("Staff")
doctors, nurses, patients = st.tabs(["Doctors", "Nurses", "Patient accounts"])
SHIFTS = ["Morning", "Evening", "Night"]


def accounts(role, table, current=None, key=None):
    """Pick an unused account of this role (or keep the current one)."""
    options = {None: "No account", **{r["user_id"]: r["username"] for r in ui.rows(
        f"SELECT user_id, username FROM UserAccount WHERE role = %s AND (user_id = %s OR user_id NOT IN "
        f"(SELECT user_id FROM {table} WHERE user_id IS NOT NULL))", [role, current])}}
    return st.selectbox("Login account", list(options), list(options).index(current),
                        format_func=options.get, key=key)


def save(table, id_column, row_id, values):
    if row_id:
        sets = ", ".join(f"{c} = %s" for c in values)
        ui.execute(f"UPDATE {table} SET {sets} WHERE {id_column} = %s", [*values.values(), row_id])
    else:
        marks = ", ".join(["%s"] * len(values))
        ui.execute(f"INSERT INTO {table} ({', '.join(values)}) VALUES ({marks})", list(values.values()))


def choose(table, id_column):
    options = {None: "Add new", **{r[id_column]: r["name"] for r in ui.rows(f"SELECT * FROM {table} ORDER BY name")}}
    row_id = st.selectbox(f"Record in {table}", list(options), format_func=options.get)
    found = ui.rows(f"SELECT * FROM {table} WHERE {id_column} = %s", [row_id])
    return row_id, found[0] if found else {}


with doctors:
    ui.table("SELECT doc_id, name, specialty, shift, phone FROM Doctors ORDER BY name")
    did, d = choose("Doctors", "doc_id")
    with st.form(f"doctor{did}"):
        v = {
            "SSN": st.text_input("SSN", d.get("SSN", "")).strip(),
            "name": st.text_input("Name", d.get("name", "")).strip(),
            "sex": st.radio("Sex", ["M", "F"], int(d.get("sex") == "F"), horizontal=True),
            "birth_date": st.date_input("Birth date", d.get("birth_date"), date(1930, 1, 1), date.today()),
            "phone": st.text_input("Phone", d.get("phone") or "") or None,
            "specialty": st.text_input("Specialty", d.get("specialty", "")).strip(),
            "degree": st.text_input("Degree", d.get("degree") or "") or None,
            "shift": st.selectbox("Shift", SHIFTS, SHIFTS.index(d.get("shift", "Morning"))),
            "start_date": st.date_input("Start date", d.get("start_date", date.today()), date(1970, 1, 1)),
            "user_id": accounts("Doctor", "Doctors", d.get("user_id")),
        }
        if st.form_submit_button("Save doctor"):
            booked = did and v["shift"] != d["shift"] and ui.rows(
                "SELECT 1 FROM Appointments WHERE doc_id = %s AND status = 'Scheduled' LIMIT 1", [did])
            if not all([v["SSN"], v["name"], v["specialty"], v["birth_date"]]):
                st.error("Enter the SSN, name, specialty and birth date.")
            elif booked:
                st.error("Close or cancel this doctor's scheduled appointments before changing the shift.")
            else:
                save("Doctors", "doc_id", did, v)

with nurses:
    ui.table("SELECT nurse_id, name, shift, grade, phone FROM Nurses ORDER BY name")
    nid, n = choose("Nurses", "nurse_id")
    with st.form(f"nurse{nid}"):
        v = {
            "name": st.text_input("Name", n.get("name", "")).strip(),
            "phone": st.text_input("Phone", n.get("phone") or "") or None,
            "shift": st.selectbox("Shift", SHIFTS, SHIFTS.index(n.get("shift", "Morning"))),
            "grade": st.text_input("Grade", n.get("grade") or "") or None,
            "user_id": accounts("Nurse", "Nurses", n.get("user_id")),
        }
        if st.form_submit_button("Save nurse"):
            if v["name"]:
                save("Nurses", "nurse_id", nid, v)
            else:
                st.error("Enter a name.")

with patients:
    pid = ui.pick("Patient", ui.PATIENTS)
    if pid:
        current = ui.rows("SELECT user_id FROM Patients WHERE patient_id = %s", [pid])[0]["user_id"]
        user = accounts("Patient", "Patients", current, key=f"link{pid}")
        if st.button("Save link"):
            ui.execute("UPDATE Patients SET user_id = %s WHERE patient_id = %s", [user, pid])
