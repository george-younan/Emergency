"""Fill the hospital database with mock data.

    pip install "PyMySQL[rsa]" argon2-cffi
    python seed.py            # seeds an empty database
    python seed.py --reset    # DELETES all rows first, then seeds

Reads the [mysql] section of .streamlit/secrets.toml. Needs Python 3.11+.
All data is invented. Run it from the project root.
"""
import argparse
import random
import sys
import tomllib
from datetime import date, datetime, time, timedelta

import pymysql
from argon2 import PasswordHasher

DEMO_PASSWORD = "Password123!"  # every mock account uses this; local development only
N_PATIENTS, N_DOCTORS, N_NURSES = 60, 12, 18

rng = random.Random(42)
TODAY = date.today()
NOW = datetime.now().replace(second=0, microsecond=0)

# Children come before parents, so deleting in this order respects the foreign keys.
TABLES = [
    "Cancellation_Refund", "Payment", "Prescription_Item", "Prescriptions",
    "Used_In", "Assists_In", "Performs", "Operations", "Machines",
    "Room_Reservation", "Admission", "Appointments", "Treatment", "UploadedFile",
    "Patient_Medical_History", "Urgent_Patient", "Non_Urgent_Patient",
    "Patients", "Doctors", "Nurses", "ContactRequest", "UserAccount",
    "Rooms", "Medications", "Insurance_Company",
]

MALE = ["Ahmed", "Mohamed", "Omar", "Youssef", "Karim", "Mina", "Tarek", "Hassan", "Mark", "Ali"]
FEMALE = ["Mariam", "Nour", "Salma", "Farida", "Habiba", "Marina", "Yasmin", "Laila", "Hana", "Sara"]
LAST = ["Hassan", "Ibrahim", "Mostafa", "Fahmy", "Nabil", "Samir", "Adel", "Gamal", "Fouad", "Sobhy"]
SPECIALTIES = ["Cardiology", "Neurology", "Orthopedics", "Pediatrics", "General Surgery",
               "Internal Medicine", "Emergency Medicine"]
SHIFT_HOURS = {"Morning": range(8, 16), "Evening": range(16, 24), "Night": range(0, 8)}
REASONS = ["Routine checkup", "Follow-up", "Chest pain", "Headache", "Back pain", "Fever"]


def person_name(sex):
    return f"{rng.choice(MALE if sex == 'M' else FEMALE)} {rng.choice(LAST)}"


def phone():
    return f"000-{rng.randrange(10**7):07d}"  # deliberately not a real number


def birth_date(min_age, max_age):
    return TODAY - timedelta(days=rng.randint(min_age * 365, max_age * 365))


def insert(cur, table, **row):
    """Insert one row and return its auto-increment id (0 if the table has none)."""
    cols = ", ".join(row)
    marks = ", ".join(["%s"] * len(row))
    cur.execute(f"INSERT INTO {table} ({cols}) VALUES ({marks})", list(row.values()))
    return cur.lastrowid


def seed(cur):
    hasher = PasswordHasher()

    def account(username, role):
        return insert(cur, "UserAccount", username=username,
                      password_hash=hasher.hash(DEMO_PASSWORD), role=role)

    admins = [account(f"admin{i}", "Admin") for i in range(1, 3)]

    companies = [insert(cur, "Insurance_Company", company_name=name,
                        coverage_pct=pct, contact_phone=phone())
                 for name, pct in [("Demo Health", 80), ("Sample Care", 60),
                                   ("Test Mutual", 90), ("Mock Assurance", 50)]]

    doctors = {}  # doc_id -> shift
    for i in range(1, N_DOCTORS + 1):
        sex = rng.choice("MF")
        shift = ["Morning", "Evening", "Night"][i % 3]
        doc_id = insert(
            cur, "Doctors", SSN=f"MOCK-{i:05d}", name=person_name(sex), sex=sex,
            birth_date=birth_date(30, 62), phone=phone(), specialty=rng.choice(SPECIALTIES),
            degree=rng.choice(["MBBCh", "MSc", "MD", "PhD"]), shift=shift,
            start_date=TODAY - timedelta(days=rng.randint(100, 3000)),
            user_id=account(f"doctor{i}", "Doctor"))
        doctors[doc_id] = shift

    nurses = [insert(cur, "Nurses", name=person_name(rng.choice("MF")), phone=phone(),
                     shift=rng.choice(list(SHIFT_HOURS)),
                     grade=rng.choice(["Junior", "Senior", "Head"]),
                     user_id=account(f"nurse{i}", "Nurse"))
              for i in range(1, N_NURSES + 1)]

    patients = {}  # patient_id -> insured (bool)
    for i in range(1, N_PATIENTS + 1):
        sex = rng.choice("MF")
        ptype = "Urgent" if i % 4 == 0 else "Non_Urgent"
        company = rng.choice(companies) if rng.random() < 0.7 else None
        pid = insert(
            cur, "Patients", name=person_name(sex), phone_number=phone(),
            relative_phone=phone(), birth_date=birth_date(1, 90), sex=sex,
            patient_type=ptype, pre_checkup_results="Mock result: no notes.",
            blood_pressure=f"{rng.randint(95, 160)}/{rng.randint(60, 100)}",
            heart_rate=rng.randint(55, 120), temperature=round(rng.uniform(36.0, 39.0), 1),
            company_id=company,
            user_id=account(f"patient{i}", "Patient") if i <= 20 else None)
        patients[pid] = company is not None
        if ptype == "Urgent":
            insert(cur, "Urgent_Patient", patient_id=pid, triage_level=rng.randint(1, 5))
        else:
            insert(cur, "Non_Urgent_Patient", patient_id=pid, discharge_notes=None)
        for record in rng.sample(["Hypertension", "Type 2 diabetes", "Asthma",
                                  "Penicillin allergy", "Previous fracture"], rng.randint(0, 2)):
            insert(cur, "Patient_Medical_History", patient_id=pid, medical_record=record)
        if rng.random() < 0.3:
            insert(cur, "UploadedFile", file_name=f"lab_report_{i}.pdf",
                   file_path=f"uploads/mock/lab_report_{i}.pdf",
                   file_type="application/pdf", patient_id=pid)
    patient_ids = list(patients)

    for pid in patient_ids:
        insert(cur, "Treatment", doc_id=rng.choice(list(doctors)), patient_id=pid,
               start_date=TODAY - timedelta(days=rng.randint(0, 365)),
               weekly_hours=rng.choice([0.5, 1, 2, 3]), notes=None)

    def pay(pid, payment_for, amount, when, status="Paid", appt=None, adm=None):
        methods = ["Cash", "Card", "Online"] + (["Insurance"] if patients[pid] else [])
        return insert(cur, "Payment", amount=amount, payment_date=when,
                      method=rng.choice(methods), status=status, payment_for=payment_for,
                      patient_id=pid, appointment_id=appt, admission_id=adm)

    # Appointments: inside the doctor's shift, never double-booked.
    doc_taken, patient_taken = set(), set()
    made = 0
    while made < 150:
        doc_id, pid = rng.choice(list(doctors)), rng.choice(patient_ids)
        day = TODAY + timedelta(days=rng.randint(-90, 30))
        slot = time(rng.choice(SHIFT_HOURS[doctors[doc_id]]), rng.choice([0, 30]))
        if (doc_id, day, slot) in doc_taken or (pid, day, slot) in patient_taken:
            continue
        doc_taken.add((doc_id, day, slot))
        patient_taken.add((pid, day, slot))
        if day < TODAY:
            status = rng.choices(["Completed", "Cancelled", "No_Show"], [8, 1, 1])[0]
        else:
            status = rng.choices(["Scheduled", "Cancelled"], [9, 1])[0]
        appt = insert(cur, "Appointments", appointment_date=day, time_slot=slot,
                      status=status, reason=rng.choice(REASONS), patient_id=pid, doc_id=doc_id)
        made += 1

        paid_at = min(datetime.combine(day, slot), NOW) - timedelta(days=1)
        amount = rng.choice([200, 300, 450, 600])
        if status == "Completed":
            pay(pid, "Appointment", amount, paid_at, appt=appt)
        elif status == "Cancelled":
            payment = pay(pid, "Appointment", amount, paid_at, appt=appt)
            # A 'Processed' refund makes a trigger mark the payment 'Refunded'.
            insert(cur, "Cancellation_Refund", cancel_date=paid_at + timedelta(hours=2),
                   refund_amount=amount, reason="Appointment cancelled",
                   status=rng.choice(["Pending", "Approved", "Processed"]), payment_id=payment)

    # Rooms: O* are operating theatres. G-103 is closed, so nothing books it.
    for code, rtype, cap, avail in [
        ("G-101", "General", 4, "Available"), ("G-102", "General", 4, "Available"),
        ("G-103", "General", 4, "Unavailable"), ("P-201", "Private", 1, "Available"),
        ("P-202", "Private", 1, "Available"), ("I-301", "ICU", 2, "Available"),
        ("O-401", "Operating", 1, "Available"), ("O-402", "Operating", 1, "Available"),
    ]:
        insert(cur, "Rooms", room_code=code, room_type=rtype, capacity=cap, availability=avail)

    # One entry per free bed, so capacity can't be exceeded.
    beds = ["G-101"] * 4 + ["G-102"] * 4 + ["P-201", "P-202"] + ["I-301"] * 2
    rng.shuffle(beds)

    # 8 current admissions, 20 finished ones, 2 cancelled; each for a different patient.
    chosen = rng.sample(patient_ids, 30)
    for n, pid in enumerate(chosen):
        if n < 8:
            status, start, end = "Active", NOW - timedelta(days=rng.randint(1, 10)), None
        else:
            status = "Discharged" if n < 28 else "Cancelled"
            start = NOW - timedelta(days=rng.randint(30, 300))
            end = start + timedelta(days=rng.randint(1, 12)) if status == "Discharged" else None
        adm = insert(cur, "Admission", admission_date=start, discharge_date=end,
                     reason=rng.choice(REASONS), status=status, patient_id=pid)
        if status == "Active":
            insert(cur, "Room_Reservation", start_date=start, end_date=None,
                   status="Active", admission_id=adm, room_code=beds.pop())
        elif status == "Discharged":
            insert(cur, "Room_Reservation", start_date=start, end_date=end, status="Completed",
                   admission_id=adm, room_code=rng.choice(["G-101", "G-102", "P-201", "I-301"]))
            pay(pid, "Admission", rng.randrange(1500, 20000, 250), end,
                status=rng.choice(["Paid", "Paid", "Paid", "Pending"]), adm=adm)

    machines = [insert(cur, "Machines", machine_type=kind,
                       last_maintenance=TODAY - timedelta(days=rng.randint(5, 200)),
                       doc_id=rng.choice(list(doctors)))
                for kind in ["Ventilator", "Anesthesia Unit", "ECG Monitor", "C-Arm",
                             "Defibrillator", "Ultrasound"]]

    # Every operation gets its own day, so staff and machines can never clash.
    for offset in rng.sample(range(-60, 30), 25):
        when = datetime.combine(TODAY + timedelta(days=offset), time(rng.randint(8, 18)))
        if offset < 0:
            status = rng.choices(["Completed", "Cancelled"], [9, 1])[0]
        else:
            status = "Scheduled"
        op = insert(cur, "Operations", status=status, time_stamp=when,
                    room_code=rng.choice(["O-401", "O-402"]), patient_id=rng.choice(patient_ids))
        for doc_id in rng.sample(list(doctors), rng.randint(1, 2)):
            insert(cur, "Performs", doc_id=doc_id, op_id=op)
        for nurse_id in rng.sample(nurses, rng.randint(1, 3)):
            insert(cur, "Assists_In", nurse_id=nurse_id, op_id=op)
        for machine_id in rng.sample(machines, rng.randint(1, 3)):
            insert(cur, "Used_In", machine_id=machine_id, op_id=op)

    meds = [insert(cur, "Medications", med_name=name, description="Mock entry")
            for name in ["Paracetamol", "Ibuprofen", "Amoxicillin", "Metformin",
                         "Amlodipine", "Omeprazole", "Salbutamol", "Atorvastatin"]]
    for _ in range(80):
        day = TODAY - timedelta(days=rng.randint(0, 120))
        presc = insert(cur, "Prescriptions", prescription_date=day,
                       patient_id=rng.choice(patient_ids), doc_id=rng.choice(list(doctors)))
        for med in rng.sample(meds, rng.randint(1, 3)):
            insert(cur, "Prescription_Item", prescription_id=presc, med_id=med,
                   dose="1 unit (mock)", times_per_day=rng.randint(1, 3), start_date=day,
                   end_date=day + timedelta(days=rng.randint(3, 30)))

    for i in range(1, 16):
        status = rng.choice(["New", "In_Progress", "Resolved"])
        insert(cur, "ContactRequest", sender_name=person_name(rng.choice("MF")),
               email=f"visitor{i}@example.com", phone=None,
               message="Mock message: I would like to ask about visiting hours.",
               status=status, handled_by=None if status == "New" else rng.choice(admins))


def main():
    parser = argparse.ArgumentParser(description="Seed the hospital database with mock data.")
    parser.add_argument("--reset", action="store_true", help="delete ALL existing rows first")
    args = parser.parse_args()

    with open(".streamlit/secrets.toml", "rb") as f:
        config = tomllib.load(f)["mysql"]
    conn = pymysql.connect(**{**config, "port": int(config["port"])})
    try:
        cur = conn.cursor()
        if args.reset:
            for table in TABLES:
                cur.execute(f"DELETE FROM {table}")
        else:
            for table in TABLES:
                cur.execute(f"SELECT 1 FROM {table} LIMIT 1")
                if cur.fetchall():
                    sys.exit(f"{table} already has data. Use --reset to wipe and reseed.")
        seed(cur)
        conn.commit()  # all or nothing: an error above leaves the database unchanged
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    print(f"Done. Log in as admin1, doctor1, nurse1 or patient1; password: {DEMO_PASSWORD}")


if __name__ == "__main__":
    main()