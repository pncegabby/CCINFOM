-- 1. Create database
CREATE DATABASE IF NOT EXISTS animo_fitness_db;
USE animo_fitness_db;

-- 1. Drop existing tables for a clean reset
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS bookings;
DROP TABLE IF EXISTS member_attendance;
DROP TABLE IF EXISTS membership_subscriptions;
DROP TABLE IF EXISTS classes;
DROP TABLE IF EXISTS staff;
DROP TABLE IF EXISTS plan_details;
DROP TABLE IF EXISTS membership_plans;
DROP TABLE IF EXISTS members;


-- 2. Create the tables
CREATE TABLE members (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    fullname VARCHAR(255) NOT NULL,
    email varchar(254) UNIQUE NOT NULL,
    phone_no varchar(20) NOT NULL,
    member_status ENUM('Active', 'Inactive') DEFAULT 'Inactive' NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL
);

CREATE INDEX idx_members_status_created_at ON members(member_status, created_at);

-- Membership Plans
CREATE TABLE membership_plans (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    description VARCHAR(500) NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL
);

-- Plan Details (immutable fee & duration versions per plan)
CREATE TABLE plan_details (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    plan_id BIGINT UNSIGNED NOT NULL,
    fee DECIMAL(10, 2) NOT NULL,
    duration_days INT NOT NULL,
    status ENUM('Active', 'Inactive') DEFAULT 'Active' NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
    active_detail_flag TINYINT GENERATED ALWAYS AS (
        IF(status = 'Active', 1, NULL)
    ) STORED,

    CONSTRAINT chk_positive_fee
        CHECK (fee >= 0),
    CONSTRAINT chk_positive_days
        CHECK (duration_days > 0),
    CONSTRAINT uq_active_plan_detail
        UNIQUE (plan_id, active_detail_flag),
    CONSTRAINT fk_plan_details_plan
        FOREIGN KEY (plan_id) REFERENCES membership_plans(id)
        ON DELETE RESTRICT
);

-- Attendance Record Management
CREATE TABLE member_attendance (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    member_id BIGINT UNSIGNED NOT NULL,
    check_in_time DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL,
    check_out_time DATETIME NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
    open_session_flag TINYINT GENERATED ALWAYS AS (
        IF(check_out_time IS NULL, 1, NULL)
    ) STORED,
    CONSTRAINT chk_attendance_times
        CHECK (check_out_time IS NULL OR check_out_time > check_in_time),
    CONSTRAINT uq_open_session_lock UNIQUE (member_id, open_session_flag),
    CONSTRAINT fk_attendance_member
        FOREIGN KEY (member_id) REFERENCES members(id)
        ON DELETE RESTRICT
);
CREATE INDEX idx_attendance_checkin ON member_attendance (check_in_time);
CREATE INDEX idx_attendance_member ON member_attendance (member_id);

-- Staff table
CREATE TABLE staff (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    fullname VARCHAR(100) NOT NULL,
    role ENUM('Trainer', 'Receptionist', 'Manager') NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    phone_no VARCHAR(20) DEFAULT NULL,
    monthly_salary DECIMAL(10,2) NOT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,

    CONSTRAINT staff_chk_1
        CHECK (monthly_salary >= 0)

) DEFAULT CHARSET=utf8mb4;


-- Scheduled classes table
CREATE TABLE classes (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    trainer_id BIGINT UNSIGNED NOT NULL,
    title VARCHAR(150) NOT NULL,
    fee DECIMAL(10,2) NOT NULL,
    capacity INT NOT NULL,
    room_number VARCHAR(20) NOT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    starts_at DATETIME NOT NULL,
    ends_at DATETIME NOT NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_classes_trainer
        FOREIGN KEY (trainer_id)
        REFERENCES staff(id)
        ON DELETE RESTRICT,

    CONSTRAINT chk_classes_capacity CHECK (capacity > 0),
    CONSTRAINT chk_classes_fee CHECK (fee >= 0),
    CONSTRAINT chk_classes_time CHECK (ends_at > starts_at)
) DEFAULT CHARSET=utf8mb4;

-- Membership Subscriptions
CREATE TABLE membership_subscriptions (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, 
    member_id BIGINT UNSIGNED NOT NULL, 
    plan_detail_id BIGINT UNSIGNED NOT NULL,
    status ENUM('Active', 'Cancelled', 'Expired') DEFAULT 'Active' NOT NULL,
    start_date DATE NOT NULL, 
    end_date DATE NOT NULL, 
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP NOT NULL, 
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,

    CONSTRAINT chk_end_start_date
        CHECK (end_date >= start_date),

    CONSTRAINT fk_member
        FOREIGN KEY (member_id) REFERENCES members(id)
        ON DELETE RESTRICT,

    CONSTRAINT fk_subscription_plan_detail
        FOREIGN KEY (plan_detail_id) REFERENCES plan_details(id)
        ON DELETE RESTRICT
);

CREATE INDEX idx_subs_end_date ON membership_subscriptions (end_date);

-- Class Bookings Record Management
CREATE TABLE bookings (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    class_id BIGINT UNSIGNED NOT NULL,
    member_id BIGINT UNSIGNED NOT NULL,
    status ENUM('Pending', 'Confirmed', 'Attended', 'Canceled') DEFAULT 'Pending' NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP NOT NULL,
    active_booking_flag TINYINT GENERATED ALWAYS AS (
        IF(status IN ('Pending', 'Confirmed', 'Attended'), 1, NULL)
    ) STORED,
    CONSTRAINT uq_active_member_class UNIQUE (member_id, class_id, active_booking_flag),
    CONSTRAINT fk_booking_class
        FOREIGN KEY (class_id) REFERENCES classes(id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_booking_member
        FOREIGN KEY (member_id) REFERENCES members(id)
        ON DELETE RESTRICT
);

CREATE INDEX idx_bookings_class_status ON bookings (class_id, status);
CREATE INDEX idx_bookings_member ON bookings (member_id);

-- Payments Table
CREATE TABLE payments (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    member_id BIGINT UNSIGNED NOT NULL,
    subscription_id BIGINT UNSIGNED NULL,
    booking_id BIGINT UNSIGNED NULL,
    reference_no VARCHAR(50) UNIQUE NULL,
    amount DECIMAL(10, 2) NOT NULL,
    payment_method ENUM('cash', 'gcash') NOT NULL,
    is_refunded BOOLEAN DEFAULT FALSE NOT NULL,
    refunded_at TIMESTAMP NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,

    CONSTRAINT chk_positive_amount
        CHECK (amount >= 0),
    CONSTRAINT chk_payment_source
        CHECK ((subscription_id IS NOT NULL AND booking_id IS NULL) OR (booking_id IS NOT NULL AND subscription_id IS NULL)),
    CONSTRAINT chk_refunded_date
        CHECK ((is_refunded = FALSE AND refunded_at IS NULL) OR (is_refunded = TRUE AND refunded_at IS NOT NULL AND refunded_at >= created_at)),
    
    CONSTRAINT fk_payments_member
        FOREIGN KEY (member_id) REFERENCES members(id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_payments_subscription
        FOREIGN KEY (subscription_id) REFERENCES membership_subscriptions(id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_payments_booking
        FOREIGN KEY (booking_id) REFERENCES bookings(id)
        ON DELETE RESTRICT

);

CREATE INDEX idx_payments_method_created ON payments (payment_method, created_at);
