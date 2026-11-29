-- 1. Create database
CREATE DATABASE IF NOT EXISTS animo_fitness_db;
USE animo_fitness_db;

-- 1. Drop existing tables for a clean reset
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS class_bookings;
DROP TABLE IF EXISTS member_attendance;
DROP TABLE IF EXISTS attendance;
DROP TABLE IF EXISTS membership_subscriptions;
DROP TABLE IF EXISTS member_attendance;
DROP TABLE IF EXISTS membership_subscriptions;
DROP TABLE IF EXISTS classes;
DROP TABLE IF EXISTS staff;
DROP TABLE IF EXISTS membership_plans;
DROP TABLE IF EXISTS members;


-- 2. Create the tables
CREATE TABLE members (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    fullname VARCHAR(255) NOT NULL,
    email varchar(254) NOT NULL UNIQUE,
    phone_no varchar(20) NOT NULL,
    member_status ENUM('Active', 'Inactive') DEFAULT 'Inactive' NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL
);

-- Membership Plan Subscriptions
CREATE TABLE membership_plans (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, -- Not using BINARY(16) because it is a simple DB app
    name VARCHAR(150) NOT NULL,
    description VARCHAR(500),
    fee DECIMAL(10, 2) NOT NULL CHECK (fee >= 0),
    duration_days INT NOT NULL CHECK (duration_days > 0),
    status ENUM('Active', 'Inactive', 'Archived') DEFAULT 'Active' NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL
) ENGINE=InnoDB; -- Explicitly stating the engine even if its the default

-- Attendance Record Management
CREATE TABLE member_attendance (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    member_id BIGINT UNSIGNED NOT NULL,
    check_in_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    check_out_time DATETIME NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    open_session_flag TINYINT GENERATED ALWAYS AS (
        IF(check_out_time IS NULL, 1, NULL)
    ) STORED,
    CONSTRAINT chk_attendance_times
        CHECK (check_out_time IS NULL OR check_out_time > check_in_time),
    CONSTRAINT uq_open_session_lock UNIQUE (member_id, open_session_flag),
    CONSTRAINT fk_attendance_member
        FOREIGN KEY (member_id) REFERENCES members(id)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;
CREATE INDEX idx_attendance_checkin ON attendance (check_in_time);
CREATE INDEX idx_attendance_member ON attendance (member_id);

-- Staff table
CREATE TABLE staff (
    id INT NOT NULL AUTO_INCREMENT,
    fullname VARCHAR(100) NOT NULL,
    role VARCHAR(50) NOT NULL,
    email VARCHAR(255) NOT NULL,
    phone_no VARCHAR(20) DEFAULT NULL,
    monthly_salary DECIMAL(10,2) NOT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),

    CONSTRAINT staff_chk_1
        CHECK (monthly_salary >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- Scheduled classes table
CREATE TABLE classes (
    id INT NOT NULL AUTO_INCREMENT,
    trainer_id INT NOT NULL,
    title VARCHAR(150) NOT NULL,
    fee DECIMAL(10,2) NOT NULL,
    capacity INT NOT NULL,
    room_number VARCHAR(20) NOT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    starts_at DATETIME NOT NULL,
    ends_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),

    KEY fk_classes_trainer (trainer_id),

    CONSTRAINT fk_classes_trainer
        FOREIGN KEY (trainer_id)
        REFERENCES staff(id)
        ON DELETE RESTRICT,

    CONSTRAINT chk_classes_capacity CHECK (capacity > 0),
    CONSTRAINT chk_classes_fee CHECK (fee >= 0),
    CONSTRAINT chk_classes_time CHECK (ends_at > starts_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Membership Subscriptions
CREATE TABLE membership_subscriptions (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, 
    member_id BIGINT UNSIGNED NOT NULL, 
    plan_id BIGINT UNSIGNED NOT NULL, 
    status ENUM('Active', 'Cancelled', 'Expired') DEFAULT 'Active' NOT NULL, 
    start_date DATE NOT NULL, 
    end_date DATE NOT NULL, 
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP NOT NULL, 
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,

    CHECK (end_date >= start_date),

    CONSTRAINT fk_member
        FOREIGN KEY (member_id) REFERENCES members(id),

    CONSTRAINT fk_membership_plan
        FOREIGN KEY (plan_id) REFERENCES membership_plans(id)
);
<<<<<<< HEAD

-- Class Bookings Record Management
CREATE TABLE bookings (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    class_id INT NOT NULL,
    member_id BIGINT UNSIGNED NOT NULL,
    status ENUM('Pending', 'Confirmed', 'Attended', 'Canceled') NOT NULL DEFAULT 'Pending',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    active_booking_flag TINYINT GENERATED ALWAYS AS (
        IF(status IN ('Pending', 'Confirmed', 'Attended'), 1, NULL)
    ) STORED,
    CONSTRAINT uq_active_member_class UNIQUE (member_id, class_id, active_booking_flag),
    CONSTRAINT fk_booking_class
        FOREIGN KEY (class_id) REFERENCES classes(id)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_booking_member
        FOREIGN KEY (member_id) REFERENCES members(id)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;

CREATE INDEX idx_bookings_class_status ON bookings (class_id, status);
CREATE INDEX idx_bookings_member ON bookings (member_id);
=======
>>>>>>> 809365a7e1a9a1cb3384891e456f55ba48bb3a71
