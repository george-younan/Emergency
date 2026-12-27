
-- ---------- Prescriptions --------------------------------------------
CREATE TABLE Prescriptions (
  prescription_id   INT UNSIGNED NOT NULL AUTO_INCREMENT,
  prescription_date DATE         NOT NULL,
  patient_id        INT UNSIGNED NOT NULL,
  doc_id            INT UNSIGNED NOT NULL,
  PRIMARY KEY (prescription_id),
  KEY ix_presc_patient (patient_id),
  KEY ix_presc_doc (doc_id),
  CONSTRAINT fk_presc_patient FOREIGN KEY (patient_id) REFERENCES Patients(patient_id),
  CONSTRAINT fk_presc_doc     FOREIGN KEY (doc_id)     REFERENCES Doctors(doc_id)
) ENGINE=InnoDB;

CREATE TABLE Prescription_Item (                        -- Contains_Med (Prescription M:N Medication)
  prescription_id INT UNSIGNED NOT NULL,
  med_id          INT UNSIGNED NOT NULL,
  dose            VARCHAR(50)  NOT NULL,
  times_per_day   TINYINT UNSIGNED NOT NULL,
  start_date      DATE         NOT NULL,
  end_date        DATE         NULL,
  PRIMARY KEY (prescription_id, med_id),
  KEY ix_item_med (med_id),
  CONSTRAINT ck_item_times CHECK (times_per_day BETWEEN 1 AND 24),
  CONSTRAINT ck_item_dates CHECK (end_date IS NULL OR end_date >= start_date),
  CONSTRAINT fk_item_presc FOREIGN KEY (prescription_id) REFERENCES Prescriptions(prescription_id)
    ON DELETE CASCADE,
  CONSTRAINT fk_item_med   FOREIGN KEY (med_id) REFERENCES Medications(med_id)
) ENGINE=InnoDB;

