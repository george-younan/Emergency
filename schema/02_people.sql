
-- ---------- People ---------------------------------------------------
CREATE TABLE Patients (
  patient_id         INT UNSIGNED NOT NULL AUTO_INCREMENT,
  name               VARCHAR(100) NOT NULL,
  phone_number       VARCHAR(20)  NULL,
  relative_phone     VARCHAR(20)  NULL,
  birth_date         DATE         NOT NULL,
  sex                ENUM('M','F') NOT NULL,
  patient_type       ENUM('Urgent','Non_Urgent') NOT NULL,   -- subtype discriminator
  -- Current values; edited in place through the GUI (no history kept).
  pre_checkup_results TEXT        NULL,
  blood_pressure     VARCHAR(7)   NULL,                      -- e.g. '120/80'
  heart_rate         SMALLINT UNSIGNED NULL,                 -- bpm
  temperature        DECIMAL(4,1) NULL,                      -- degrees C
  company_id         INT UNSIGNED NULL,
  user_id            INT UNSIGNED NULL,
  PRIMARY KEY (patient_id),
  UNIQUE KEY uq_patient_user (user_id),
  UNIQUE KEY uq_patient_type (patient_id, patient_type),     -- target of the subtype FKs
  CONSTRAINT ck_bp   CHECK (blood_pressure IS NULL OR blood_pressure REGEXP '^[0-9]{2,3}/[0-9]{2,3}$'),
  CONSTRAINT ck_hr   CHECK (heart_rate  IS NULL OR heart_rate  BETWEEN 20 AND 300),
  CONSTRAINT ck_temp CHECK (temperature IS NULL OR temperature BETWEEN 25 AND 45),
  CONSTRAINT fk_patient_company FOREIGN KEY (company_id) REFERENCES Insurance_Company(company_id)
    ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT fk_patient_user FOREIGN KEY (user_id) REFERENCES UserAccount(user_id)
    ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB;

-- Urgent / Non-urgent specialisation. The fixed patient_type column + composite
-- FK makes the two subtypes DISJOINT (a patient has exactly one type).
CREATE TABLE Urgent_Patient (
  patient_id     INT UNSIGNED NOT NULL,
  patient_type   ENUM('Urgent','Non_Urgent') NOT NULL DEFAULT 'Urgent',
  triage_level   TINYINT UNSIGNED NOT NULL,                  -- 1 = most critical .. 5 = least
  PRIMARY KEY (patient_id),
  CONSTRAINT ck_urgent_type   CHECK (patient_type = 'Urgent'),
  CONSTRAINT ck_triage_level  CHECK (triage_level BETWEEN 1 AND 5),
  CONSTRAINT fk_urgent_patient FOREIGN KEY (patient_id, patient_type)
    REFERENCES Patients(patient_id, patient_type) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE Non_Urgent_Patient (
  patient_id     INT UNSIGNED NOT NULL,
  patient_type   ENUM('Urgent','Non_Urgent') NOT NULL DEFAULT 'Non_Urgent',
  discharge_notes TEXT        NULL,
  PRIMARY KEY (patient_id),
  CONSTRAINT ck_nonurgent_type CHECK (patient_type = 'Non_Urgent'),
  CONSTRAINT fk_nonurgent_patient FOREIGN KEY (patient_id, patient_type)
    REFERENCES Patients(patient_id, patient_type) ON DELETE CASCADE
) ENGINE=InnoDB;

-- Multi-valued attribute of Patients: any number of history entries each.
CREATE TABLE Patient_Medical_History (
  history_id     INT UNSIGNED NOT NULL AUTO_INCREMENT,
  patient_id     INT UNSIGNED NOT NULL,
  medical_record TEXT         NOT NULL,
  PRIMARY KEY (history_id),
  KEY ix_history_patient (patient_id),
  CONSTRAINT fk_history_patient FOREIGN KEY (patient_id) REFERENCES Patients(patient_id)
    ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE UploadedFile (
  file_id        INT UNSIGNED NOT NULL AUTO_INCREMENT,
  file_name      VARCHAR(255) NOT NULL,
  file_path      VARCHAR(500) NOT NULL,
  file_type      VARCHAR(50)  NULL,
  uploaded_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  patient_id     INT UNSIGNED NOT NULL,
  PRIMARY KEY (file_id),
  KEY ix_file_patient (patient_id),
  CONSTRAINT fk_file_patient FOREIGN KEY (patient_id) REFERENCES Patients(patient_id)
    ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE Doctors (
  doc_id         INT UNSIGNED NOT NULL AUTO_INCREMENT,
  SSN            VARCHAR(20)  NOT NULL,
  name           VARCHAR(100) NOT NULL,
  sex            ENUM('M','F') NOT NULL,
  birth_date     DATE         NOT NULL,
  phone          VARCHAR(20)  NULL,
  specialty      VARCHAR(80)  NOT NULL,
  degree         VARCHAR(80)  NULL,
  shift          ENUM('Morning','Evening','Night') NOT NULL,
  start_date     DATE         NOT NULL,
  user_id        INT UNSIGNED NULL,
  PRIMARY KEY (doc_id),
  UNIQUE KEY uq_doc_ssn  (SSN),
  UNIQUE KEY uq_doc_user (user_id),
  CONSTRAINT fk_doc_user FOREIGN KEY (user_id) REFERENCES UserAccount(user_id)
    ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB;

CREATE TABLE Nurses (
  nurse_id       INT UNSIGNED NOT NULL AUTO_INCREMENT,
  name           VARCHAR(100) NOT NULL,
  phone          VARCHAR(20)  NULL,
  shift          ENUM('Morning','Evening','Night') NOT NULL,
  grade          VARCHAR(30)  NULL,
  user_id        INT UNSIGNED NULL,
  PRIMARY KEY (nurse_id),
  UNIQUE KEY uq_nurse_user (user_id),
  CONSTRAINT fk_nurse_user FOREIGN KEY (user_id) REFERENCES UserAccount(user_id)
    ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB;

