
-- =====================================================================
-- SECTION 2 : VIEW
-- =====================================================================
CREATE OR REPLACE VIEW v_room_occupancy AS
SELECT r.room_code, r.room_type, r.capacity, r.availability,
       COUNT(rr.reservation_id)                AS occupied_now,
       r.capacity - COUNT(rr.reservation_id)   AS free_places
FROM Rooms r
LEFT JOIN Room_Reservation rr
       ON rr.room_code = r.room_code
      AND rr.status IN ('Reserved','Active')
      AND rr.start_date <= NOW()
      AND COALESCE(rr.end_date, '9999-12-31 23:59:59') > NOW()
GROUP BY r.room_code, r.room_type, r.capacity, r.availability;

