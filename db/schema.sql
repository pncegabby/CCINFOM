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
    
)