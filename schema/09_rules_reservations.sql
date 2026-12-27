DELIMITER $$

-- ---------- Room reservations: type, availability, capacity, overlap ---
CREATE PROCEDURE sp_check_reservation(
  IN p_id INT UNSIGNED, IN p_adm INT UNSIGNED, IN p_room VARCHAR(10),
  IN p_start DATETIME, IN p_end DATETIME, IN p_status VARCHAR(10))
BEGIN
  DECLARE v_cap     INT;
  DECLARE v_type    VARCHAR(10);
  DECLARE v_avail   VARCHAR(12);
  DECLARE v_adm_st  VARCHAR(12);
  DECLARE v_cnt     INT;
  DECLARE v_end     DATETIME;

  IF p_status IN ('Reserved','Active') THEN
    SET v_end = COALESCE(p_end, '9999-12-31 23:59:59');

    -- FOR UPDATE locks the room row so two concurrent bookings cannot both pass.
    SELECT capacity, room_type, availability INTO v_cap, v_type, v_avail
      FROM Rooms WHERE room_code = p_room FOR UPDATE;

    IF v_type = 'Operating' THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Operating rooms cannot be reserved for admissions';
    END IF;
    IF v_avail = 'Unavailable' THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Room is marked Unavailable';
    END IF;

    SELECT status INTO v_adm_st FROM Admission WHERE admission_id = p_adm;
    IF v_adm_st = 'Cancelled' THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Cannot reserve a room for a cancelled admission';
    END IF;

    -- Capacity: overlapping live reservations in the same room.
    SELECT COUNT(*) INTO v_cnt FROM Room_Reservation
     WHERE room_code = p_room AND reservation_id <> COALESCE(p_id, 0)
       AND status IN ('Reserved','Active')
       AND start_date < v_end
       AND COALESCE(end_date, '9999-12-31 23:59:59') > p_start;
    IF v_cnt >= v_cap THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Room capacity reached for the requested period';
    END IF;

    -- One admission cannot occupy two rooms at the same time.
    SELECT COUNT(*) INTO v_cnt FROM Room_Reservation
     WHERE admission_id = p_adm AND reservation_id <> COALESCE(p_id, 0)
       AND status IN ('Reserved','Active')
       AND start_date < v_end
       AND COALESCE(end_date, '9999-12-31 23:59:59') > p_start;
    IF v_cnt > 0 THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This admission already has an overlapping room reservation';
    END IF;
  END IF;
END$$

CREATE TRIGGER trg_res_bi BEFORE INSERT ON Room_Reservation FOR EACH ROW
  CALL sp_check_reservation(NULL, NEW.admission_id, NEW.room_code, NEW.start_date, NEW.end_date, NEW.status)$$
CREATE TRIGGER trg_res_bu BEFORE UPDATE ON Room_Reservation FOR EACH ROW
  CALL sp_check_reservation(OLD.reservation_id, NEW.admission_id, NEW.room_code, NEW.start_date, NEW.end_date, NEW.status)$$

DELIMITER ;