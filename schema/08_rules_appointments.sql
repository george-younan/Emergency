DELIMITER $$

-- Shift hours (EDIT HERE if the hospital uses different ones):
--   Morning 08:00-15:59 | Evening 16:00-23:59 | Night 00:00-07:59
CREATE FUNCTION fn_slot_in_shift(p_shift VARCHAR(10), p_slot TIME)
RETURNS TINYINT(1) DETERMINISTIC
BEGIN
  RETURN CASE p_shift
           WHEN 'Morning' THEN p_slot >= '08:00:00' AND p_slot < '16:00:00'
           WHEN 'Evening' THEN p_slot >= '16:00:00'
           WHEN 'Night'   THEN p_slot <  '08:00:00'
           ELSE 0
         END;
END$$

-- ---------- Appointments: doctor must be on shift ----------------------
CREATE PROCEDURE sp_check_appointment(IN p_doc INT UNSIGNED, IN p_slot TIME, IN p_status VARCHAR(12))
BEGIN
  DECLARE v_shift VARCHAR(10);
  IF p_status NOT IN ('Cancelled','No_Show') THEN
    SELECT shift INTO v_shift FROM Doctors WHERE doc_id = p_doc;
    IF v_shift IS NOT NULL AND fn_slot_in_shift(v_shift, p_slot) = 0 THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Appointment slot is outside the doctor''s shift';
    END IF;
  END IF;
END$$

CREATE TRIGGER trg_appt_bi BEFORE INSERT ON Appointments FOR EACH ROW
  CALL sp_check_appointment(NEW.doc_id, NEW.time_slot, NEW.status)$$
CREATE TRIGGER trg_appt_bu BEFORE UPDATE ON Appointments FOR EACH ROW
  CALL sp_check_appointment(NEW.doc_id, NEW.time_slot, NEW.status)$$

DELIMITER ;