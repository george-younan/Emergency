
-- ---------- Operations -----------------------------------------------
-- pre_checkup_results lives on Patients only (no checkup happens in theatre).
CREATE TABLE Operations (
  op_id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
  status         ENUM('Scheduled','In_Progress','Completed','Cancelled') NOT NULL DEFAULT 'Scheduled',
  time_stamp     DATETIME     NOT NULL,
  room_code      VARCHAR(10)  NOT NULL,
  patient_id     INT UNSIGNED NOT NULL,
  live_time      DATETIME GENERATED ALWAYS AS (IF(status = 'Cancelled', NULL, time_stamp)) STORED,
  PRIMARY KEY (op_id),
  UNIQUE KEY uq_room_time (room_code, live_time),      -- no two live operations in a room at once
  KEY ix_op_patient (patient_id),
  CONSTRAINT fk_op_room    FOREIGN KEY (room_code)  REFERENCES Rooms(room_code),
  CONSTRAINT fk_op_patient FOREIGN KEY (patient_id) REFERENCES Patients(patient_id)
) ENGINE=InnoDB;

CREATE TABLE Performs (                                 -- Doctor M:N Operation
  doc_id         INT UNSIGNED NOT NULL,
  op_id          INT UNSIGNED NOT NULL,
  PRIMARY KEY (doc_id, op_id),
  KEY ix_perf_op (op_id),
  CONSTRAINT fk_perf_doc FOREIGN KEY (doc_id) REFERENCES Doctors(doc_id),
  CONSTRAINT fk_perf_op  FOREIGN KEY (op_id)  REFERENCES Operations(op_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE Assists_In (                               -- Nurse M:N Operation
  nurse_id       INT UNSIGNED NOT NULL,
  op_id          INT UNSIGNED NOT NULL,
  PRIMARY KEY (nurse_id, op_id),
  KEY ix_assist_op (op_id),
  CONSTRAINT fk_assist_nurse FOREIGN KEY (nurse_id) REFERENCES Nurses(nurse_id),
  CONSTRAINT fk_assist_op    FOREIGN KEY (op_id)    REFERENCES Operations(op_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE Machines (
  machine_id       INT UNSIGNED NOT NULL AUTO_INCREMENT,
  machine_type     VARCHAR(80)  NOT NULL,
  last_maintenance DATE         NULL,
  doc_id           INT UNSIGNED NULL,                  -- Supervises: one doctor per machine (1:N)
  PRIMARY KEY (machine_id),
  KEY ix_machine_doc (doc_id),
  CONSTRAINT fk_machine_doc FOREIGN KEY (doc_id) REFERENCES Doctors(doc_id)
    ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE Used_In (                                  -- Machine M:N Operation (was Machines.op_id)
  machine_id     INT UNSIGNED NOT NULL,
  op_id          INT UNSIGNED NOT NULL,
  PRIMARY KEY (machine_id, op_id),
  KEY ix_used_op (op_id),
  CONSTRAINT fk_used_machine FOREIGN KEY (machine_id) REFERENCES Machines(machine_id),
  CONSTRAINT fk_used_op      FOREIGN KEY (op_id)      REFERENCES Operations(op_id) ON DELETE CASCADE
) ENGINE=InnoDB;

