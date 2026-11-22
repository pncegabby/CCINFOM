
-- Provisional attendance schema
-- Coordinate with Craig before merging into the main schema.

CREATE TABLE IF NOT EXISTS member_attendance (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    member_id BIGINT UNSIGNED NOT NULL,
    check_in_time DATETIME NOT NULL,
    check_out_time DATETIME DEFAULT NULL,
    created_at TIMESTAMP NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),

    KEY idx_attendance_checkin (check_in_time),
    KEY idx_attendance_member_open (member_id, check_out_time),

    CONSTRAINT fk_attendance_member
        FOREIGN KEY (member_id)
        REFERENCES members(id)
        ON DELETE RESTRICT,

    CONSTRAINT chk_attendance_checkout
        CHECK (
            check_out_time IS NULL
            OR check_out_time > check_in_time
        )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
