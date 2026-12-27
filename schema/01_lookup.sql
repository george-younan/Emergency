
-- ---------- Lookup / system ------------------------------------------
CREATE TABLE Insurance_Company (
  company_id     INT UNSIGNED  NOT NULL AUTO_INCREMENT,
  company_name   VARCHAR(100)  NOT NULL,
  coverage_pct   DECIMAL(5,2)  NOT NULL,
  contact_phone  VARCHAR(20)   NULL,
  PRIMARY KEY (company_id),
  UNIQUE KEY uq_company_name (company_name),
  CONSTRAINT ck_coverage CHECK (coverage_pct BETWEEN 0 AND 100)
) ENGINE=InnoDB;

CREATE TABLE UserAccount (
  user_id        INT UNSIGNED  NOT NULL AUTO_INCREMENT,
  username       VARCHAR(50)   NOT NULL,
  password_hash  VARCHAR(255)  NOT NULL,          -- store bcrypt/argon2 output, never plain text
  role           ENUM('Admin','Doctor','Nurse','Patient') NOT NULL,
  created_at     DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id),
  UNIQUE KEY uq_username (username)
) ENGINE=InnoDB;

CREATE TABLE ContactRequest (
  request_id     INT UNSIGNED  NOT NULL AUTO_INCREMENT,
  sender_name    VARCHAR(100)  NOT NULL,
  email          VARCHAR(120)  NULL,
  phone          VARCHAR(20)   NULL,
  message        TEXT          NOT NULL,
  status         ENUM('New','In_Progress','Resolved') NOT NULL DEFAULT 'New',
  created_at     DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  handled_by     INT UNSIGNED  NULL,              -- Admin account (checked by trigger)
  PRIMARY KEY (request_id),
  CONSTRAINT ck_contact_way CHECK (email IS NOT NULL OR phone IS NOT NULL),
  CONSTRAINT fk_contact_handler FOREIGN KEY (handled_by) REFERENCES UserAccount(user_id)
    ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB;

CREATE TABLE Rooms (
  room_code      VARCHAR(10)   NOT NULL,
  room_type      ENUM('General','Private','ICU','Operating') NOT NULL,
  capacity       TINYINT UNSIGNED NOT NULL DEFAULT 1,
  -- Administrative flag only (set by staff, e.g. closed for cleaning/repair).
  -- Real-time occupancy is derived: see view v_room_occupancy.
  availability   ENUM('Available','Unavailable') NOT NULL DEFAULT 'Available',
  PRIMARY KEY (room_code),
  CONSTRAINT ck_room_capacity CHECK (capacity >= 1)
) ENGINE=InnoDB;

CREATE TABLE Medications (
  med_id         INT UNSIGNED  NOT NULL AUTO_INCREMENT,
  med_name       VARCHAR(100)  NOT NULL,
  description    TEXT          NULL,
  PRIMARY KEY (med_id),
  UNIQUE KEY uq_med_name (med_name)
) ENGINE=InnoDB;

