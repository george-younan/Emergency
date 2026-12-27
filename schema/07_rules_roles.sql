DELIMITER $$

-- ---------- Account role must match the profile that uses it ----------
CREATE PROCEDURE sp_assert_role(IN p_user_id INT UNSIGNED, IN p_expected VARCHAR(10), IN p_what VARCHAR(40))
BEGIN
  DECLARE v_role VARCHAR(10);
  DECLARE v_msg  VARCHAR(128);
  IF p_user_id IS NOT NULL THEN
    SELECT role INTO v_role FROM UserAccount WHERE user_id = p_user_id;
    IF v_role IS NULL OR v_role <> p_expected THEN
      SET v_msg = CONCAT(p_what, ' must reference an account with role ', p_expected);
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = v_msg;
    END IF;
  END IF;
END$$

CREATE TRIGGER trg_patients_bi BEFORE INSERT ON Patients FOR EACH ROW
  CALL sp_assert_role(NEW.user_id, 'Patient', 'Patients.user_id')$$
CREATE TRIGGER trg_patients_bu BEFORE UPDATE ON Patients FOR EACH ROW
  CALL sp_assert_role(NEW.user_id, 'Patient', 'Patients.user_id')$$
CREATE TRIGGER trg_doctors_bi BEFORE INSERT ON Doctors FOR EACH ROW
  CALL sp_assert_role(NEW.user_id, 'Doctor', 'Doctors.user_id')$$
CREATE TRIGGER trg_doctors_bu BEFORE UPDATE ON Doctors FOR EACH ROW
  CALL sp_assert_role(NEW.user_id, 'Doctor', 'Doctors.user_id')$$
CREATE TRIGGER trg_nurses_bi BEFORE INSERT ON Nurses FOR EACH ROW
  CALL sp_assert_role(NEW.user_id, 'Nurse', 'Nurses.user_id')$$
CREATE TRIGGER trg_nurses_bu BEFORE UPDATE ON Nurses FOR EACH ROW
  CALL sp_assert_role(NEW.user_id, 'Nurse', 'Nurses.user_id')$$
CREATE TRIGGER trg_contact_bi BEFORE INSERT ON ContactRequest FOR EACH ROW
  CALL sp_assert_role(NEW.handled_by, 'Admin', 'ContactRequest.handled_by')$$
CREATE TRIGGER trg_contact_bu BEFORE UPDATE ON ContactRequest FOR EACH ROW
  CALL sp_assert_role(NEW.handled_by, 'Admin', 'ContactRequest.handled_by')$$

-- Reverse direction: an account that already owns a profile cannot change role.
CREATE TRIGGER trg_useraccount_bu BEFORE UPDATE ON UserAccount FOR EACH ROW
BEGIN
  IF NEW.role <> OLD.role AND (
        EXISTS (SELECT 1 FROM Patients WHERE user_id = OLD.user_id)
     OR EXISTS (SELECT 1 FROM Doctors  WHERE user_id = OLD.user_id)
     OR EXISTS (SELECT 1 FROM Nurses   WHERE user_id = OLD.user_id)) THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'Cannot change role of an account linked to a patient/doctor/nurse profile';
  END IF;
END$$

DELIMITER ;