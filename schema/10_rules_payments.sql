DELIMITER $$

-- ---------- Payments: target must belong to the paying patient ---------
CREATE PROCEDURE sp_check_payment(IN p_patient INT UNSIGNED, IN p_appt INT UNSIGNED, IN p_adm INT UNSIGNED)
BEGIN
  DECLARE v_owner INT UNSIGNED;
  IF p_appt IS NOT NULL THEN
    SELECT patient_id INTO v_owner FROM Appointments WHERE appointment_id = p_appt;
    IF v_owner <> p_patient THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Payment patient does not match the appointment''s patient';
    END IF;
  END IF;
  IF p_adm IS NOT NULL THEN
    SELECT patient_id INTO v_owner FROM Admission WHERE admission_id = p_adm;
    IF v_owner <> p_patient THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Payment patient does not match the admission''s patient';
    END IF;
  END IF;
END$$

CREATE TRIGGER trg_pay_bi BEFORE INSERT ON Payment FOR EACH ROW
  CALL sp_check_payment(NEW.patient_id, NEW.appointment_id, NEW.admission_id)$$
CREATE TRIGGER trg_pay_bu BEFORE UPDATE ON Payment FOR EACH ROW
  CALL sp_check_payment(NEW.patient_id, NEW.appointment_id, NEW.admission_id)$$

-- ---------- Refunds: only for paid money, never more than was paid -----
CREATE PROCEDURE sp_check_refund(IN p_payment INT UNSIGNED, IN p_amount DECIMAL(10,2))
BEGIN
  DECLARE v_amount DECIMAL(10,2);
  DECLARE v_status VARCHAR(10);
  SELECT amount, status INTO v_amount, v_status FROM Payment WHERE payment_id = p_payment;
  IF v_status NOT IN ('Paid','Refunded') THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Only a paid payment can be refunded';
  END IF;
  IF p_amount > v_amount THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Refund amount exceeds the original payment';
  END IF;
END$$

CREATE TRIGGER trg_refund_bi BEFORE INSERT ON Cancellation_Refund FOR EACH ROW
  CALL sp_check_refund(NEW.payment_id, NEW.refund_amount)$$
CREATE TRIGGER trg_refund_bu BEFORE UPDATE ON Cancellation_Refund FOR EACH ROW
  CALL sp_check_refund(NEW.payment_id, NEW.refund_amount)$$

-- When a refund is processed, mark the payment as Refunded automatically.
CREATE TRIGGER trg_refund_ai AFTER INSERT ON Cancellation_Refund FOR EACH ROW
BEGIN
  IF NEW.status = 'Processed' THEN
    UPDATE Payment SET status = 'Refunded' WHERE payment_id = NEW.payment_id;
  END IF;
END$$
CREATE TRIGGER trg_refund_au AFTER UPDATE ON Cancellation_Refund FOR EACH ROW
BEGIN
  IF NEW.status = 'Processed' THEN
    UPDATE Payment SET status = 'Refunded' WHERE payment_id = NEW.payment_id;
  END IF;
END$$

DELIMITER ;