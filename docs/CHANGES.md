# Hospital DB - change log (v1 -> v2)

Files: `hospital_schema.sql` (MySQL 8.0.16+), `design_review.html` (ERD + relation diagram).

## A. Changes to the ERD / relations

| # | Change | Justification |
|---|--------|---------------|
| 1 | `Patients.admission_date` removed | Admission data lives in `Admission` (`patient_id` FK). Keeping it in both places allows contradictions. |
| 2 | Vitals (`blood_pressure`, `heart_rate`, `temperature`) and `pre_checkup_results` **kept** in `Patients` as single current values | Your decision: edited in place from the GUI, no history. Added range/format CHECKs so bad GUI input is rejected. |
| 3 | `pre_checkup_results` removed from `Operations` | Your decision: no checkup happens during an operation. |
| 4 | `Machines.op_id` removed; new link table `Used_In(machine_id, op_id)` | A machine is used in many operations over time; the old FK limited it to one. |
| 5 | `Machines.doc_id` kept (Supervises, 1:N, nullable, `ON DELETE SET NULL`) | A machine has one supervising doctor; losing a doctor should not delete the machine. |
| 6 | `Machines.lst_maintenance` renamed `last_maintenance` | Assumed typo (the PDF text was OCR'd). Revert if intentional. |
| 7 | `Treatment` kept as the table for **Treats**; `start_date` added to its primary key | You are right: Treats is the Doctor-Patient relationship, and `weekly_hours` is a legitimate relationship attribute (my earlier point 5 was wrong). Adding `start_date` to the key lets the same doctor treat the same patient in separate periods. |
| 8 | `Patients.patient_type` added (Urgent / Non_Urgent) | Makes the specialisation disjoint and mandatory in plain SQL (see B1). |
| 9 | `Patient_Medical_History` given a surrogate key `history_id`; `medical_record` is the text | The PDF showed `medical record, patient id`; read as a multi-valued attribute (many entries per patient). Tell me if `medical_record` was meant to be an ID instead. |
| 10 | `Payment.appointment_id` and `Payment.admission_id` added (nullable FKs); `payment_for` is now an ENUM | Replaces a free-text "what was paid for" with real relationships (resolves gap 6). |
| 11 | `Rooms.availability` is now an **administrative** flag (`Available` / `Unavailable`); live occupancy comes from view `v_room_occupancy` | Occupancy derived from reservations cannot go stale. |

Not adopted (from my earlier suggestion list): Department, Insurance_Policy, Vitals history, Invoice, Lab tables, Nurse assignment, Audit log, operation duration/type. Say the word and I will add any of them.

## B. Rules resolved in SQL

| # | Gap | Fix |
|---|-----|-----|
| 1 | Urgent/Non-urgent not disjoint | Subtype tables carry a fixed `patient_type` with a composite FK to `Patients(patient_id, patient_type)` + CHECK. A patient cannot be in both. Totality: `patient_type` is NOT NULL, but the matching subtype row must still be inserted by the GUI. |
| 2 | Account role vs profile (your point 4) | Triggers: `Patients`/`Doctors`/`Nurses.user_id` must reference the matching role; `handled_by` must be an Admin; a linked account cannot change role. One account per profile (UNIQUE). |
| 3 | Doctor double-booked | UNIQUE (`doc_id`, date, `live_slot`); `live_slot` is NULL for Cancelled/No_Show so those slots can be rebooked. |
| 4 | Patient double-booked | Same trick on (`patient_id`, date, `live_slot`). |
| 5 | Appointment outside doctor's shift | Trigger + `fn_slot_in_shift`. **Assumed hours**: Morning 08-16, Evening 16-24, Night 00-08. Edit the function if different. |
| 6 | Slot grid | CHECK: slots start on :00 or :30 (assumption). |
| 7 | Several active admissions | UNIQUE on (`patient_id`, `active_flag`): one Active admission per patient. CHECKs tie `discharge_date` to `status`. |
| 8 | Room overlap / capacity | `sp_check_reservation`: capacity per overlapping period, no Operating rooms for admissions, no Unavailable rooms, no cancelled admissions, one room at a time per admission. It locks the room row so concurrent bookings cannot both pass. |
| 9 | Operating-room clashes | Operations must be in an `Operating` room; UNIQUE (`room_code`, `live_time`). |
| 10 | Staff/machine clashes | Triggers on `Performs`, `Assists_In`, `Used_In` (and on moving an operation): no doctor, nurse or machine in two live operations with the same `time_stamp`. Limitation: operations have no duration, so only identical timestamps clash. |
| 11 | Payment target mismatch | CHECK that exactly one of appointment/admission matches `payment_for`; trigger that the target belongs to the paying patient. |
| 12 | Refund > payment, duplicates | UNIQUE (`payment_id`); trigger: refund <= payment amount, payment must be Paid; Processed refund sets payment to Refunded. |
| 13 | `ON DELETE` rules | RESTRICT for clinical/financial history; CASCADE for files, history notes, subtype rows, prescription items, operation link rows; SET NULL for optional references. |
| 14 | Misc. validation | Unique SSN, username, medication and company names; coverage 0-100; amounts > 0; date order checks; triage 1-5 (assumed scale). |

## C. Things to know

- **Not executed yet**: there is no MySQL server on this machine, so the script has been written and desk-checked but not run. Run it on a scratch database first and send me any error.
- MySQL below 8.0.16 ignores CHECK constraints.
- Trigger/procedure section uses `DELIMITER`; if your GUI connector rejects it, run those statements one by one.
- Passwords: store only bcrypt/argon2 hashes in `password_hash`, computed by the GUI app.
