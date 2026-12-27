
-- ---------- Patient activity -----------------------------------------
-- "Treats" relationship (Doctor M:N Patient). start_date is part of the key
-- so the same doctor can treat the same patient in separate periods.
CREATE TABLE Treatment (
  doc_id         INT UNSIGNED NOT NULL,
  patient_id     INT UNSIGNED NOT NULL,
  start_date     DATE         NOT NULL,
  weekly_hours   DECIMAL(4,1) NOT NULL,
  notes          TEXT         NULL,
  PRIMARY KEY (doc_id, patient_id, start_date),
  KEY ix_treat_patient (patient_id),
  CONSTRAINT ck_weekly_hours CHECK (weekly_hours > 0 AND weekly_hours <= 168),
  CONSTRAINT fk_treat_doc     FOREIGN KEY (doc_id)     REFERENCES Doctors(doc_id),
  CONSTRAINT fk_treat_patient FOREIGN KEY (patient_id) REFERENCES Patients(patient_id)
) ENGINE=InnoDB;

CREATE TABLE Appointments (
  appointment_id   INT UNSIGNED NOT NULL AUTO_INCREMENT,
  appointment_date DATE         NOT NULL,
  time_slot        TIME         NOT NULL,             -- slot start, 30-minute grid
  status           ENUM('Scheduled','Completed','Cancelled','No_Show') NOT NULL DEFAULT 'Scheduled',
  reason           VARCHAR(255) NULL,
  patient_id       INT UNSIGNED NOT NULL,
  doc_id           INT UNSIGNED NOT NULL,
  -- NULL when the appointment no longer holds the slot. UNIQUE ignores NULLs,
  -- so cancelled slots can be re-booked while live ones cannot be double-booked.
  live_slot        TIME GENERATED ALWAYS AS
                   (IF(status IN ('Cancelled','No_Show'), NULL, time_slot)) STORED,
  PRIMARY KEY (appointment_id),
  UNIQUE KEY uq_doc_slot     (doc_id,     appointment_date, live_slot),
  UNIQUE KEY uq_patient_slot (patient_id, appointment_date, live_slot),
  CONSTRAINT ck_slot_grid CHECK (MINUTE(time_slot) IN (0,30) AND SECOND(time_slot) = 0),
  CONSTRAINT fk_appt_patient FOREIGN KEY (patient_id) REFERENCES Patients(patient_id),
  CONSTRAINT fk_appt_doc     FOREIGN KEY (doc_id)     REFERENCES Doctors(doc_id)
) ENGINE=InnoDB;

CREATE TABLE Admission (
  admission_id   INT UNSIGNED NOT NULL AUTO_INCREMENT,
  admission_date DATETIME     NOT NULL,
  discharge_date DATETIME     NULL,
  reason         VARCHAR(255) NULL,
  status         ENUM('Active','Discharged','Cancelled') NOT NULL DEFAULT 'Active',
  patient_id     INT UNSIGNED NOT NULL,
  -- 1 while Active, NULL otherwise: UNIQUE => at most ONE active admission per patient.
  active_flag    TINYINT GENERATED ALWAYS AS (IF(status = 'Active', 1, NULL)) STORED,
  PRIMARY KEY (admission_id),
  UNIQUE KEY uq_one_active_admission (patient_id, active_flag),
  CONSTRAINT ck_discharge_order CHECK (discharge_date IS NULL OR discharge_date >= admission_date),
  CONSTRAINT ck_discharge_status CHECK (
        (status = 'Active'     AND discharge_date IS NULL)
     OR (status = 'Discharged' AND discharge_date IS NOT NULL)
     OR  status = 'Cancelled'),
  CONSTRAINT fk_adm_patient FOREIGN KEY (patient_id) REFERENCES Patients(patient_id)
) ENGINE=InnoDB;

CREATE TABLE Room_Reservation (
  reservation_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
  start_date     DATETIME     NOT NULL,
  end_date       DATETIME     NULL,                  -- NULL = open ended (until discharge)
  status         ENUM('Reserved','Active','Completed','Cancelled') NOT NULL DEFAULT 'Reserved',
  admission_id   INT UNSIGNED NOT NULL,
  room_code      VARCHAR(10)  NOT NULL,
  PRIMARY KEY (reservation_id),
  KEY ix_res_room (room_code, start_date),
  KEY ix_res_adm  (admission_id),
  CONSTRAINT ck_res_dates CHECK (end_date IS NULL OR end_date >= start_date),
  CONSTRAINT fk_res_adm  FOREIGN KEY (admission_id) REFERENCES Admission(admission_id),
  CONSTRAINT fk_res_room FOREIGN KEY (room_code)    REFERENCES Rooms(room_code)
) ENGINE=InnoDB;

-- Payment now points at WHAT it pays for (appointment or admission) through
-- real foreign keys instead of free text.
CREATE TABLE Payment (
  payment_id     INT UNSIGNED NOT NULL AUTO_INCREMENT,
  amount         DECIMAL(10,2) NOT NULL,
  payment_date   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  method         ENUM('Cash','Card','Insurance','Online') NOT NULL,
  status         ENUM('Pending','Paid','Failed','Refunded') NOT NULL DEFAULT 'Pending',
  payment_for    ENUM('Appointment','Admission','Other') NOT NULL,
  patient_id     INT UNSIGNED NOT NULL,
  appointment_id INT UNSIGNED NULL,
  admission_id   INT UNSIGNED NULL,
  PRIMARY KEY (payment_id),
  KEY ix_pay_patient (patient_id),
  CONSTRAINT ck_pay_amount CHECK (amount > 0),
  CONSTRAINT ck_pay_target CHECK (
        (payment_for = 'Appointment' AND appointment_id IS NOT NULL AND admission_id IS NULL)
     OR (payment_for = 'Admission'   AND admission_id   IS NOT NULL AND appointment_id IS NULL)
     OR (payment_for = 'Other'       AND appointment_id IS NULL     AND admission_id IS NULL)),
  CONSTRAINT fk_pay_patient FOREIGN KEY (patient_id)     REFERENCES Patients(patient_id),
  CONSTRAINT fk_pay_appt    FOREIGN KEY (appointment_id) REFERENCES Appointments(appointment_id),
  CONSTRAINT fk_pay_adm     FOREIGN KEY (admission_id)   REFERENCES Admission(admission_id)
) ENGINE=InnoDB;

CREATE TABLE Cancellation_Refund (
  refund_id      INT UNSIGNED NOT NULL AUTO_INCREMENT,
  cancel_date    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  refund_amount  DECIMAL(10,2) NOT NULL,
  reason         VARCHAR(255) NULL,
  status         ENUM('Pending','Approved','Processed','Rejected') NOT NULL DEFAULT 'Pending',
  payment_id     INT UNSIGNED NOT NULL,
  PRIMARY KEY (refund_id),
  UNIQUE KEY uq_refund_payment (payment_id),           -- one refund per payment (1:1)
  CONSTRAINT ck_refund_amount CHECK (refund_amount > 0),
  CONSTRAINT fk_refund_payment FOREIGN KEY (payment_id) REFERENCES Payment(payment_id)
) ENGINE=InnoDB;

