from datetime import date, datetime, time

import streamlit as st

import ui

ui.title("Operations")
view, new, manage, machines = st.tabs(["Schedule", "New operation", "Status and team", "Machines"])
# link table, id column, label, query
TEAM = [
    ("Performs", "doc_id", "Doctors", ui.DOCTORS),
    ("Assists_In", "nurse_id", "Nurses", "SELECT nurse_id id, CONCAT(name, ' (#', nurse_id, ')') label FROM Nurses"),
    ("Used_In", "machine_id", "Machines",
     "SELECT machine_id id, CONCAT(machine_type, ' (#', machine_id, ')') label FROM Machines"),
]


def choose_team(key, current=None):
    chosen = []
    for link, column, label, sql in TEAM:
        options = {r["id"]: r["label"] for r in ui.rows(sql)}
        default = [r[column] for r in ui.rows(f"SELECT {column} FROM {link} WHERE op_id = %s", [current])]
        chosen.append(st.multiselect(label, list(options), default, format_func=options.get, key=key + link))
    return chosen


def save_team(cur, op, chosen):
    for (link, column, *_), ids in zip(TEAM, chosen):
        cur.execute(f"DELETE FROM {link} WHERE op_id = %s", [op])
        for i in ids:
            cur.execute(f"INSERT INTO {link} ({column}, op_id) VALUES (%s, %s)", [i, op])


with view:
    ui.table("SELECT o.op_id, o.time_stamp, o.room_code, p.name patient, o.status, "
             "(SELECT GROUP_CONCAT(d.name SEPARATOR ', ') FROM Performs x JOIN Doctors d USING (doc_id) "
             "WHERE x.op_id = o.op_id) doctors FROM Operations o JOIN Patients p USING (patient_id) "
             "ORDER BY o.time_stamp DESC")

with new:
    pid = ui.pick("Patient", ui.PATIENTS)
    room = ui.pick("Operating room", "SELECT room_code id, room_code label FROM Rooms "
                   "WHERE room_type = 'Operating' AND availability = 'Available'")
    day = st.date_input("Date", date.today(), min_value=date.today())
    at = st.time_input("Time", time(9))
    chosen = choose_team("new")
    if st.button("Schedule operation", type="primary", disabled=not (pid and room)):
        if not chosen[0]:
            st.error("Choose at least one doctor.")
        else:
            def create(cur):
                cur.execute("INSERT INTO Operations (time_stamp, room_code, patient_id) VALUES (%s, %s, %s)",
                            [datetime.combine(day, at), room, pid])
                save_team(cur, cur.lastrowid, chosen)
            ui.transaction(create, "Operation scheduled.")

with manage:
    op = ui.pick("Operation", "SELECT op_id id, CONCAT('#', op_id, ', ', time_stamp, ', ', name) label "
                 "FROM Operations JOIN Patients USING (patient_id) ORDER BY time_stamp DESC")
    if op:
        statuses = ["Scheduled", "In_Progress", "Completed", "Cancelled"]
        now = ui.rows("SELECT status FROM Operations WHERE op_id = %s", [op])[0]["status"]
        status = st.selectbox("Status", statuses, statuses.index(now), key=f"status{op}")
        chosen = choose_team(f"edit{op}", op)
        if st.button("Save operation"):
            def change(cur):
                cur.execute("UPDATE Operations SET status = %s WHERE op_id = %s", [status, op])
                save_team(cur, op, chosen)
            ui.transaction(change)

with machines:
    ui.table("SELECT m.machine_id, m.machine_type, m.last_maintenance, d.name supervisor "
             "FROM Machines m LEFT JOIN Doctors d USING (doc_id)")
    mid = ui.pick("Machine", TEAM[2][3])
    doc = ui.pick("Supervising doctor", ui.DOCTORS)
    done = st.date_input("Last maintenance", date.today(), max_value=date.today())
    if st.button("Update machine", disabled=mid is None):
        ui.execute("UPDATE Machines SET doc_id = %s, last_maintenance = %s WHERE machine_id = %s", [doc, done, mid])
