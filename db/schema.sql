-- 1. Create database
CREATE DATABASE IF NOT EXISTS animo_fitness_db;
USE animo_fitness_db;

-- 1. Drop existing tables for a clean reset
DROP TABLE IF EXISTS members;
DROP TABLE IF EXISTS membership_plans;
DROP TABLE IF EXISTS membership_subscriptions;
DROP TABLE IF EXISTS member_attendance;
DROP TABLE IF EXISTS staff;
DROP TABLE IF EXISTS classes;
DROP TABLE IF EXISTS class_bookings;
DROP TABLE IF EXISTS payments;

-- 2. Create the tables

CREATE TABLE membership_plans (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, -- Not using BINARY(16) because it is a simple DB app
    name VARCHAR(150) NOT NULL,
    description VARCHAR(500) NULL,
    fee DECIMAL(10, 2) CHECK(fee >= 0) NOT NULL,
    duration_days INT CHECK(duration_days > 0) NOT NULL,
    status ENUM('Active', 'Inactive', 'Archived') DEFAULT 'Active' NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL
) ENGINE=InnoDB; -- Explicitly stating the engine even if its the default

CREATE TABLE payments (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    member_id BIGINT UNSIGNED NOT NULL,
    subscription_id BIGINT UNSIGNED NULL,
    booking_id BIGINT UNSIGNED NULL,
    reference_no VARCHAR(20) NULL,
    amount DECIMAL(10, 2) NOT NULL CHECK (amount >= 0),
    payment_method ENUM("cash", "gcash") NOT NULL,
    is_refunded BOOLEAN NOT NULL, -- For non-cash payments (GCash, Maya, etc.)
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,

    --TODO: Fix this
    CONSTRAINT fk_members FOREIGN KEY (member_id)
        REFERENCES members(id) ON DELETE CASCADE,
    CONSTRAINT fk_subscription FOREIGN KEY (subscription_id)
        REFERENCES membership_subscriptions(id) ON DELETE CASCADE,
    CONSTRAINT fk_booking FOREIGN KEY (booking_id)
        REFERENCES class_bookings(id) ON DELETE CASCADE,

    -- Only one or the other can be null
    CONSTRAINT check_payment_target CHECK (
        (member_id IS NULL AND subscription_id IS NOT NULL) OR 
        (member_id IS NOT NULL AND subscription_id IS NULL)
    )
) ENGINE=InnoDB;