from datetime import datetime

import streamlit as st

import ui

ui.title("Admissions and rooms")
rooms, admit, stay = st.tabs(["Rooms", "Admit", "Transfer or discharge"])
ROOMS = ("SELECT room_code id, CONCAT(room_code, ', ', room_type, ' (', free_places, ' free)') label "
         "FROM v_room_occupancy WHERE room_type <> 'Operating' AND availability = 'Available' "
         "AND free_places > 0 ORDER BY 1")
RESERVE = ("INSERT INTO Room_Reservation (start_date, status, admission_id, room_code) "
           "VALUES (NOW(), 'Active', %s, %s)")
# Ends current stays; bookings that have not started yet are cancelled.
RELEASE = ("UPDATE Room_Reservation SET status = IF(start_date > NOW(), 'Cancelled', 'Completed'), "
           "end_date = IF(start_date > NOW(), end_date, NOW()) "
           "WHERE admission_id = %s AND status IN ('Reserved', 'Active')")

with rooms:
    ui.table("SELECT * FROM v_room_occupancy ORDER BY room_code")
    code = ui.pick("Room", "SELECT room_code id, CONCAT(room_code, ' is ', availability) label FROM Rooms")
    flag = st.radio("Set to", ["Available", "Unavailable"], horizontal=True)
    if st.button("Update room", disabled=code is None):
        ui.execute("UPDATE Rooms SET availability = %s WHERE room_code = %s", [flag, code])

with admit:
    pid = ui.pick("Patient", ui.PATIENTS + "")
    room = ui.pick("Room for this admission", ROOMS)
    reason = st.text_input("Reason") or None
    if st.button("Admit patient", type="primary", disabled=not (pid and room)):
        def work(cur):
            cur.execute("INSERT INTO Admission (admission_date, reason, patient_id) VALUES (NOW(), %s, %s)",
                        [reason, pid])
            cur.execute(RESERVE, [cur.lastrowid, room])
        ui.transaction(work, "Patient admitted.")

with stay:
    ui.table("SELECT a.admission_id, p.name patient, a.admission_date, r.room_code, a.reason FROM Admission a "
             "JOIN Patients p USING (patient_id) LEFT JOIN Room_Reservation r ON r.admission_id = a.admission_id "
             "AND r.status = 'Active' WHERE a.status = 'Active'")
    adm = ui.pick("Active admission",
                  "SELECT admission_id id, CONCAT(p.name, ' (admission #', admission_id, ')') label "
                  "FROM Admission a JOIN Patients p USING (patient_id) WHERE a.status = 'Active' ORDER BY p.name")
    room = ui.pick("Move to room", ROOMS)
    if st.button("Transfer", disabled=not (adm and room)):
        def move(cur):
            cur.execute(RELEASE, [adm])
            cur.execute(RESERVE, [adm, room])
        ui.transaction(move, "Patient transferred.")
    for label, status, end in (("Discharge", "Discharged", "NOW()"), ("Cancel admission", "Cancelled", "NULL")):
        if st.button(label, disabled=adm is None):
            def close(cur, status=status, end=end):
                cur.execute(RELEASE, [adm])
                cur.execute(f"UPDATE Admission SET status = %s, discharge_date = {end} WHERE admission_id = %s",
                            [status, adm])
            ui.transaction(close)
