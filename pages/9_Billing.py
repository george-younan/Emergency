import streamlit as st

import ui

ui.title("Billing")
pay, refund, insurance = st.tabs(["Payments", "Refunds", "Insurance companies"])

with pay:
    pid = ui.pick("Patient", ui.PATIENTS)
    if pid:
        ui.table("SELECT payment_id, payment_date, amount, method, status, payment_for FROM Payment "
                 "WHERE patient_id = %s ORDER BY payment_date DESC", [pid])
        cover = ui.rows("SELECT c.company_name, c.coverage_pct FROM Patients p "
                        "JOIN Insurance_Company c USING (company_id) WHERE p.patient_id = %s", [pid])
        if cover:
            st.caption(f"Insured by {cover[0]['company_name']}, coverage {cover[0]['coverage_pct']}%.")
        st.subheader("New payment")
        kind = st.radio("Payment for", ["Appointment", "Admission", "Other"], horizontal=True)
        appt = adm = None
        if kind == "Appointment":
            appt = ui.pick("Appointment", "SELECT appointment_id id, CONCAT('#', appointment_id, ', ', "
                           "appointment_date, ', ', status) label FROM Appointments WHERE patient_id = %s", [pid])
        elif kind == "Admission":
            adm = ui.pick("Admission", "SELECT admission_id id, CONCAT('#', admission_id, ', ', "
                          "admission_date, ', ', status) label FROM Admission WHERE patient_id = %s", [pid])
        amount = st.number_input("Amount", 0.01, 99999999.0, 300.0)
        method = st.selectbox("Method", ["Cash", "Card", "Online"] + (["Insurance"] if cover else []))
        status = st.selectbox("Status", ["Paid", "Pending", "Failed"])
        if st.button("Record payment", type="primary", disabled=kind != "Other" and not (appt or adm)):
            ui.execute("INSERT INTO Payment (amount, method, status, payment_for, patient_id, appointment_id, "
                       "admission_id) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                       [amount, method, status, kind, pid, appt, adm])
        st.subheader("Settle a pending payment")
        due = ui.pick("Pending payment", "SELECT payment_id id, CONCAT('#', payment_id, ', ', amount) label "
                      "FROM Payment WHERE status = 'Pending' AND patient_id = %s", [pid])
        result = st.radio("Result", ["Paid", "Failed"], horizontal=True)
        if st.button("Update payment", disabled=due is None):
            ui.execute("UPDATE Payment SET status = %s WHERE payment_id = %s", [result, due])

with refund:
    ui.table("SELECT * FROM Cancellation_Refund ORDER BY cancel_date DESC")
    st.subheader("Request a refund")
    paid = ui.pick("Paid payment", "SELECT y.payment_id id, CONCAT('#', y.payment_id, ', ', p.name, ', ', y.amount) "
                   "label FROM Payment y JOIN Patients p USING (patient_id) WHERE y.status = 'Paid' "
                   "AND y.payment_id NOT IN (SELECT payment_id FROM Cancellation_Refund)")
    if paid:
        most = float(ui.rows("SELECT amount FROM Payment WHERE payment_id = %s", [paid])[0]["amount"])
        value = st.number_input("Refund amount", 0.01, most, most, key=f"refund{paid}")
        why = st.text_input("Reason") or None
        if st.button("Request refund"):
            ui.execute("INSERT INTO Cancellation_Refund (refund_amount, reason, payment_id) VALUES (%s, %s, %s)",
                       [value, why, paid])
    st.subheader("Decide on a refund")
    rid = ui.pick("Open refund", "SELECT refund_id id, CONCAT('#', refund_id, ', ', refund_amount, ', ', status) "
                  "label FROM Cancellation_Refund WHERE status IN ('Pending', 'Approved')")
    decision = st.radio("Decision", ["Approved", "Processed", "Rejected"], horizontal=True)
    if st.button("Save decision", disabled=rid is None):
        ui.execute("UPDATE Cancellation_Refund SET status = %s WHERE refund_id = %s", [decision, rid])

with insurance:
    ui.table("SELECT * FROM Insurance_Company")
    with st.form("company", clear_on_submit=True):
        name = st.text_input("Company name").strip()
        pct = st.number_input("Coverage %", 0.0, 100.0, 50.0)
        phone = st.text_input("Contact phone") or None
        if st.form_submit_button("Add company") and name:
            ui.execute("INSERT INTO Insurance_Company (company_name, coverage_pct, contact_phone) "
                       "VALUES (%s, %s, %s)", [name, pct, phone])
