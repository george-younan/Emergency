DELIMITER $$

-- ---------- Operations: operating room only, no staff/machine clashes --
-- NOTE: an operation has a single time_stamp (no duration), so a "clash"
-- means two live operations with exactly the same time_stamp.
CREATE PROCEDURE sp_check_operation_room(IN p_room VARCHAR(10), IN p_status VARCHAR(12))
BEGIN
  DECLARE v_type  VARCHAR(10);
  DECLARE v_avail VARCHAR(12);
  IF p_status <> 'Cancelled' THEN
    SELECT room_type, availability INTO v_type, v_avail FROM Rooms WHERE room_code = p_room;
    IF v_type <> 'Operating' THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Operations must be assigned to an Operating room';
    END IF;
    IF v_avail = 'Unavailable' THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Operating room is marked Unavailable';
    END IF;
  END IF;
END$$

CREATE TRIGGER trg_op_bi BEFORE INSERT ON Operations FOR EACH ROW
  CALL sp_check_operation_room(NEW.room_code, NEW.status)$$

CREATE TRIGGER trg_op_bu BEFORE UPDATE ON Operations FOR EACH ROW
BEGIN
  CALL sp_check_operation_room(NEW.room_code, NEW.status);
  -- Moving an operation (or un-cancelling it) must not create a clash for staff/machines already assigned.
  IF NEW.status <> 'Cancelled' AND (NEW.time_stamp <> OLD.time_stamp OR OLD.status = 'Cancelled') THEN
    IF EXISTS (SELECT 1 FROM Performs a JOIN Performs b ON b.doc_id = a.doc_id AND b.op_id <> a.op_id
                 JOIN Operations o ON o.op_id = b.op_id
                WHERE a.op_id = OLD.op_id AND o.status <> 'Cancelled' AND o.time_stamp = NEW.time_stamp) THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A doctor on this operation is already operating at that time';
    END IF;
    IF EXISTS (SELECT 1 FROM Assists_In a JOIN Assists_In b ON b.nurse_id = a.nurse_id AND b.op_id <> a.op_id
                 JOIN Operations o ON o.op_id = b.op_id
                WHERE a.op_id = OLD.op_id AND o.status <> 'Cancelled' AND o.time_stamp = NEW.time_stamp) THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A nurse on this operation is already assisting at that time';
    END IF;
    IF EXISTS (SELECT 1 FROM Used_In a JOIN Used_In b ON b.machine_id = a.machine_id AND b.op_id <> a.op_id
                 JOIN Operations o ON o.op_id = b.op_id
                WHERE a.op_id = OLD.op_id AND o.status <> 'Cancelled' AND o.time_stamp = NEW.time_stamp) THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A machine on this operation is already in use at that time';
    END IF;
  END IF;
END$$

CREATE TRIGGER trg_performs_bi BEFORE INSERT ON Performs FOR EACH ROW
BEGIN
  IF EXISTS (SELECT 1 FROM Performs p
               JOIN Operations o1 ON o1.op_id = p.op_id
               JOIN Operations o2 ON o2.op_id = NEW.op_id
              WHERE p.doc_id = NEW.doc_id AND o1.status <> 'Cancelled' AND o2.status <> 'Cancelled'
                AND o1.time_stamp = o2.time_stamp) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Doctor is already assigned to an operation at that time';
  END IF;
END$$

CREATE TRIGGER trg_assists_bi BEFORE INSERT ON Assists_In FOR EACH ROW
BEGIN
  IF EXISTS (SELECT 1 FROM Assists_In p
               JOIN Operations o1 ON o1.op_id = p.op_id
               JOIN Operations o2 ON o2.op_id = NEW.op_id
              WHERE p.nurse_id = NEW.nurse_id AND o1.status <> 'Cancelled' AND o2.status <> 'Cancelled'
                AND o1.time_stamp = o2.time_stamp) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Nurse is already assigned to an operation at that time';
  END IF;
END$$

CREATE TRIGGER trg_usedin_bi BEFORE INSERT ON Used_In FOR EACH ROW
BEGIN
  IF EXISTS (SELECT 1 FROM Used_In p
               JOIN Operations o1 ON o1.op_id = p.op_id
               JOIN Operations o2 ON o2.op_id = NEW.op_id
              WHERE p.machine_id = NEW.machine_id AND o1.status <> 'Cancelled' AND o2.status <> 'Cancelled'
                AND o1.time_stamp = o2.time_stamp) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Machine is already in use at that time';
  END IF;
END$$

DELIMITER ;