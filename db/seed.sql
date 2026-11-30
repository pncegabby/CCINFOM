SET FOREIGN_KEY_CHECKS = 0;

TRUNCATE TABLE bookings;
TRUNCATE TABLE member_attendance;
TRUNCATE TABLE membership_subscriptions;
TRUNCATE TABLE classes;
TRUNCATE TABLE staff;
TRUNCATE TABLE membership_plans;
TRUNCATE TABLE members;
TRUNCATE TABLE payments;

SET FOREIGN_KEY_CHECKS = 0;

INSERT INTO membership_plans (id, name, description, fee, duration_days, status, created_at) -- No need for updated_at because it updates automatically
VALUES 
    (1,  'Day Pass',                     'Full single-day access to gym floor and locker rooms',               150.235,   1,   'Active',  '2026-01-10 08:00:00'),
    (2,  'Weekly Trial Pass',            NULL,                  60000,   7,   TRUE,  '2026-02-01 09:30:00'),
    (3,  'Student Monthly Saver',        'Discounted 30-day membership with valid school ID',                 1200.5,  30,   'Active',  '2026-02-15 10:15:00'),
    (4,  'Off-Peak Monthly',             'Access restricted to 10:00 AM - 4:00 PM on weekdays',               1450.00,  30,   'Active',  '2026-03-01 11:00:00'),
    -- Mid-Tier & Long-Term Plans (>= 2,000 PHP)
    (7,  'Quarterly Fitness Pass',       '90-day access with 1 complimentary personal training session',       499900,  90,   'Active',  '2026-04-05 08:30:00'),
    (8,  'Semi-Annual Commitment',       '180-day access with unlimited group fitness classes included',      899900, 180,   'Active',  '2026-04-18 13:20:00'),
    (9,  'Annual VIP All-Access',        '365-day access, sauna privileges, free locker, and 5 PT passes',   1599900, 365,   'Inactive',  '2026-05-01 10:00:00'),
    (10, 'Corporate Partner Monthly',    NULL,          160000,  30,   TRUE,  '2026-05-15 15:30:00'),
    -- Inactive / Deprecated Plans (for testing plan versioning history)
    (11, 'Old Standard Monthly (v1)',    'Legacy monthly plan before 2025 gym renovation rate adjustment',    160000,  30,   'Inactive', '2025-01-15 08:00:00'),
    (12, 'Promo Summer Pass 2025',       'Limited-time promotional package expired last summer',              250000,  60,   'Archived', '2025-04-01 09:00:00');

-- ----------------------------------------------------------------------------
-- Members Dummy Seed Data
-- ----------------------------------------------------------------------------

INSERT INTO members (id, fullname, email, phone_no, member_status, created_at, updated_at)
VALUES
    -- Members created within the past 30 days who are Active (should appear in the 30-day active filter)
    (1,  'Juan Dela Cruz',         'juan.delacruz@dlsu.edu.ph',   '09171234567', 'Active',   NOW() - INTERVAL 2 DAY,  NOW() - INTERVAL 2 DAY),
    (2,  'Maria Clara Santos',     'maria.clara@gmail.com',       '09182345678', 'Active',   NOW() - INTERVAL 5 DAY,  NOW() - INTERVAL 5 DAY),
    (3,  'Jose Rizal',             'jose.rizal@yahoo.com',        '09223456789', 'Active',   NOW() - INTERVAL 12 DAY, NOW() - INTERVAL 12 DAY),
    (4,  'Andres Bonifacio',       'andres.bonifacio@outlook.com','09394567890', 'Active',   NOW() - INTERVAL 20 DAY, NOW() - INTERVAL 20 DAY),
    (5,  'Geronimo Cristobal',     'geronimo.c@dlsu.edu.ph',      '09951239876', 'Active',   NOW() - INTERVAL 28 DAY, NOW() - INTERVAL 28 DAY),

    -- Members created within the past 30 days who are Inactive (tests status filtering)
    (6,  'Gabriela Silang',        'gabriela.silang@gmail.com',   '09175678901', 'Inactive', NOW() - INTERVAL 10 DAY, NOW() - INTERVAL 1 DAY),
    (7,  'Emilio Aguinaldo',       'emilio.aguinaldo@dlsu.edu.ph','09286789012', 'Inactive', NOW() - INTERVAL 18 DAY, NOW() - INTERVAL 3 DAY),

    -- Members created older than 30 days who are Active (tests date filtering: only visible when "Show All")
    (8,  'Apolinario Mabini',      'apolinario.mabini@gmail.com', '09197890123', 'Active',   NOW() - INTERVAL 45 DAY, NOW() - INTERVAL 45 DAY),
    (9,  'Melchora Aquino',        'tandang.sora@yahoo.com',      '09178901234', 'Active',   NOW() - INTERVAL 75 DAY, NOW() - INTERVAL 75 DAY),
    (10, 'Marcelo H. Del Pilar',   'marcelo.delpilar@plaridel.ph','09180123456', 'Active',   NOW() - INTERVAL 120 DAY, NOW() - INTERVAL 120 DAY),

    -- Members created older than 30 days who are Inactive
    (11, 'Antonio Luna',           'antonio.luna@gmail.com',      '09209012345', 'Inactive', NOW() - INTERVAL 60 DAY, NOW() - INTERVAL 15 DAY),
    (12, 'Patricia Reyes',         'patricia.reyes@gmail.com',    '09087654321', 'Inactive', NOW() - INTERVAL 150 DAY, NOW() - INTERVAL 30 DAY);


-- ----------------------------------------------------------------------------
-- Staff Dummy Seed Data
-- ----------------------------------------------------------------------------
INSERT INTO staff
    (id, fullname, role, email, phone_no, monthly_salary,
     is_active, created_at)
VALUES
    -- Recent trainers earning more than 10,000
    (1, 'Miguel Reyes', 'Trainer', 'miguel.reyes@example.com',
     '09171000001', 18000.00, 1, NOW() - INTERVAL 5 DAY),

    (2, 'Angela Santos', 'Trainer', 'angela.santos@example.com',
     '09171000002', 22000.00, 1, NOW() - INTERVAL 12 DAY),

    -- Trainers earning exactly or below 10,000
    (3, 'Daniel Cruz', 'Trainer', 'daniel.cruz@example.com',
     '09171000003', 10000.00, 1, NOW() - INTERVAL 8 DAY),

    (4, 'Paolo Garcia', 'Trainer', 'paolo.garcia@example.com',
     '09171000004', 9000.00, 1, NOW() - INTERVAL 15 DAY),

    -- Trainer hired more than 30 days ago
    (5, 'Isabel Torres', 'Trainer', 'isabel.torres@example.com',
     '09171000005', 25000.00, 1, NOW() - INTERVAL 60 DAY),

    -- Staff members with different roles
    (6, 'Andrea Flores', 'Manager', 'andrea.flores@example.com',
     '09171000006', 35000.00, 1, NOW() - INTERVAL 10 DAY),

    (7, 'Carlo Mendoza', 'Receptionist', 'carlo.mendoza@example.com',
     '09171000007', 15000.00, 1, NOW() - INTERVAL 7 DAY),

    (8, 'Sofia Ramos', 'Trainer', 'sofia.ramos@example.com',
     '09171000008', 19500.00, 1, NOW() - INTERVAL 20 DAY),

    -- Inactive staff
    (9, 'Bianca Lim', 'Receptionist', 'bianca.lim@example.com',
     '09171000009', 14000.00, 0, NOW() - INTERVAL 45 DAY),

    (10, 'Gabriel Aquino', 'Manager', 'gabriel.aquino@example.com',
     '09171000010', 40000.00, 1, NOW() - INTERVAL 90 DAY);


-- ----------------------------------------------------------------------------
-- Scheduled Classes Dummy Seed Data
-- ----------------------------------------------------------------------------
INSERT INTO classes
    (id, trainer_id, title, fee, capacity, room_number,
     is_active, starts_at, ends_at)
VALUES
    -- Classes that satisfy the Room 1B filter
    (1, 1, 'Morning Yoga', 250.00, 20, '1B', 1,
     TIMESTAMP(CURDATE() + INTERVAL 1 DAY, '09:00:00'),
     TIMESTAMP(CURDATE() + INTERVAL 1 DAY, '10:30:00')),

    (2, 2, 'Strength Training', 350.00, 25, '1B', 1,
     TIMESTAMP(CURDATE() + INTERVAL 2 DAY, '10:00:00'),
     TIMESTAMP(CURDATE() + INTERVAL 2 DAY, '12:00:00')),

    (3, 8, 'Full Body Workout', 300.00, 18, '1B', 1,
     TIMESTAMP(CURDATE() + INTERVAL 3 DAY, '14:00:00'),
     TIMESTAMP(CURDATE() + INTERVAL 3 DAY, '15:30:00')),

    -- Different room
    (4, 1, 'Pilates', 250.00, 20, '1A', 1,
     TIMESTAMP(CURDATE() + INTERVAL 4 DAY, '09:00:00'),
     TIMESTAMP(CURDATE() + INTERVAL 4 DAY, '10:30:00')),

    -- Exactly one hour
    (5, 2, 'Cardio Blast', 200.00, 25, '1B', 1,
     TIMESTAMP(CURDATE() + INTERVAL 5 DAY, '10:00:00'),
     TIMESTAMP(CURDATE() + INTERVAL 5 DAY, '11:00:00')),

    -- Capacity exactly 15
    (6, 3, 'Core Training', 200.00, 15, '1B', 1,
     TIMESTAMP(CURDATE() + INTERVAL 6 DAY, '13:00:00'),
     TIMESTAMP(CURDATE() + INTERVAL 6 DAY, '14:30:00')),

    -- Duration less than one hour
    (7, 4, 'Quick HIIT', 150.00, 20, '1B', 1,
     TIMESTAMP(CURDATE() + INTERVAL 7 DAY, '08:00:00'),
     TIMESTAMP(CURDATE() + INTERVAL 7 DAY, '08:45:00')),

    -- Other scheduled classes
    (8, 5, 'Boxing Fundamentals', 400.00, 30, '1A', 1,
     TIMESTAMP(CURDATE() + INTERVAL 8 DAY, '15:00:00'),
     TIMESTAMP(CURDATE() + INTERVAL 8 DAY, '17:00:00')),

    (9, 8, 'Flexibility Training', 150.00, 12, '1B', 1,
     TIMESTAMP(CURDATE() + INTERVAL 9 DAY, '09:00:00'),
     TIMESTAMP(CURDATE() + INTERVAL 9 DAY, '10:30:00')),

    -- Inactive class
    (10, 1, 'Beginner Aerobics', 200.00, 20, '2A', 0,
     TIMESTAMP(CURDATE() + INTERVAL 10 DAY, '10:00:00'),
     TIMESTAMP(CURDATE() + INTERVAL 10 DAY, '11:30:00'));



-- ----------------------------------------------------------------------------
-- Staff Dummy Seed Data
-- ----------------------------------------------------------------------------
INSERT INTO staff
    (id, fullname, role, email, phone_no, monthly_salary,
     is_active, created_at)
VALUES
    -- Recent trainers earning more than 10,000
    (1, 'Miguel Reyes', 'Trainer', 'miguel.reyes@example.com',
     '09171000001', 18000.00, 1, NOW() - INTERVAL 5 DAY),

    (2, 'Angela Santos', 'Trainer', 'angela.santos@example.com',
     '09171000002', 22000.00, 1, NOW() - INTERVAL 12 DAY),

    -- Trainers earning exactly or below 10,000
    (3, 'Daniel Cruz', 'Trainer', 'daniel.cruz@example.com',
     '09171000003', 10000.00, 1, NOW() - INTERVAL 8 DAY),

    (4, 'Paolo Garcia', 'Trainer', 'paolo.garcia@example.com',
     '09171000004', 9000.00, 1, NOW() - INTERVAL 15 DAY),

    -- Trainer hired more than 30 days ago
    (5, 'Isabel Torres', 'Trainer', 'isabel.torres@example.com',
     '09171000005', 25000.00, 1, NOW() - INTERVAL 60 DAY),

    -- Staff members with different roles
    (6, 'Andrea Flores', 'Manager', 'andrea.flores@example.com',
     '09171000006', 35000.00, 1, NOW() - INTERVAL 10 DAY),

    (7, 'Carlo Mendoza', 'Receptionist', 'carlo.mendoza@example.com',
     '09171000007', 15000.00, 1, NOW() - INTERVAL 7 DAY),

    (8, 'Sofia Ramos', 'Trainer', 'sofia.ramos@example.com',
     '09171000008', 19500.00, 1, NOW() - INTERVAL 20 DAY),

    -- Inactive staff
    (9, 'Bianca Lim', 'Receptionist', 'bianca.lim@example.com',
     '09171000009', 14000.00, 0, NOW() - INTERVAL 45 DAY),

    (10, 'Gabriel Aquino', 'Manager', 'gabriel.aquino@example.com',
     '09171000010', 40000.00, 1, NOW() - INTERVAL 90 DAY);


-- ----------------------------------------------------------------------------
-- Scheduled Classes Dummy Seed Data
-- ----------------------------------------------------------------------------
INSERT INTO classes
    (id, trainer_id, title, fee, capacity, room_number,
     is_active, starts_at, ends_at)
VALUES
    -- Classes that satisfy the Room 1B filter
    (1, 1, 'Morning Yoga', 250.00, 20, '1B', 1,
     TIMESTAMP(CURDATE() + INTERVAL 1 DAY, '09:00:00'),
     TIMESTAMP(CURDATE() + INTERVAL 1 DAY, '10:30:00')),

    (2, 2, 'Strength Training', 350.00, 25, '1B', 1,
     TIMESTAMP(CURDATE() + INTERVAL 2 DAY, '10:00:00'),
     TIMESTAMP(CURDATE() + INTERVAL 2 DAY, '12:00:00')),

    (3, 8, 'Full Body Workout', 300.00, 18, '1B', 1,
     TIMESTAMP(CURDATE() + INTERVAL 3 DAY, '14:00:00'),
     TIMESTAMP(CURDATE() + INTERVAL 3 DAY, '15:30:00')),

    -- Different room
    (4, 1, 'Pilates', 250.00, 20, '1A', 1,
     TIMESTAMP(CURDATE() + INTERVAL 4 DAY, '09:00:00'),
     TIMESTAMP(CURDATE() + INTERVAL 4 DAY, '10:30:00')),

    -- Exactly one hour
    (5, 2, 'Cardio Blast', 200.00, 25, '1B', 1,
     TIMESTAMP(CURDATE() + INTERVAL 5 DAY, '10:00:00'),
     TIMESTAMP(CURDATE() + INTERVAL 5 DAY, '11:00:00')),

    -- Capacity exactly 15
    (6, 3, 'Core Training', 200.00, 15, '1B', 1,
     TIMESTAMP(CURDATE() + INTERVAL 6 DAY, '13:00:00'),
     TIMESTAMP(CURDATE() + INTERVAL 6 DAY, '14:30:00')),

    -- Duration less than one hour
    (7, 4, 'Quick HIIT', 150.00, 20, '1B', 1,
     TIMESTAMP(CURDATE() + INTERVAL 7 DAY, '08:00:00'),
     TIMESTAMP(CURDATE() + INTERVAL 7 DAY, '08:45:00')),

    -- Other scheduled classes
    (8, 5, 'Boxing Fundamentals', 400.00, 30, '1A', 1,
     TIMESTAMP(CURDATE() + INTERVAL 8 DAY, '15:00:00'),
     TIMESTAMP(CURDATE() + INTERVAL 8 DAY, '17:00:00')),

    (9, 8, 'Flexibility Training', 150.00, 12, '1B', 1,
     TIMESTAMP(CURDATE() + INTERVAL 9 DAY, '09:00:00'),
     TIMESTAMP(CURDATE() + INTERVAL 9 DAY, '10:30:00')),

    -- Inactive class
    (10, 1, 'Beginner Aerobics', 200.00, 20, '2A', 0,
     TIMESTAMP(CURDATE() + INTERVAL 10 DAY, '10:00:00'),
     TIMESTAMP(CURDATE() + INTERVAL 10 DAY, '11:30:00'));


-- ----------------------------------------------------------------------------
-- Membership Subscriptions Dummy Seed Data
-- ----------------------------------------------------------------------------
INSERT INTO membership_subscriptions (id, member_id, plan_id, status, start_date, end_date, created_at, updated_at)
VALUES
    -- Active subscriptions created within the past 30 days
    (1,  1,  3,  'Active',    CURDATE() - INTERVAL 2 DAY,   CURDATE() + INTERVAL 28 DAY,  NOW() - INTERVAL 2 DAY,   NOW() - INTERVAL 2 DAY),
    (2,  2,  7,  'Active',    CURDATE() - INTERVAL 5 DAY,   CURDATE() + INTERVAL 85 DAY,  NOW() - INTERVAL 5 DAY,   NOW() - INTERVAL 5 DAY),
    (3,  3,  4,  'Active',    CURDATE() - INTERVAL 12 DAY,  CURDATE() + INTERVAL 18 DAY,  NOW() - INTERVAL 12 DAY,  NOW() - INTERVAL 12 DAY),
    (4,  4,  8,  'Active',    CURDATE() - INTERVAL 20 DAY,  CURDATE() + INTERVAL 160 DAY, NOW() - INTERVAL 20 DAY,  NOW() - INTERVAL 20 DAY),
    (5,  5,  3,  'Active',    CURDATE() - INTERVAL 28 DAY,  CURDATE() + INTERVAL 2 DAY,   NOW() - INTERVAL 28 DAY,  NOW() - INTERVAL 28 DAY),

    -- Cancelled subscriptions
    (6,  6,  3,  'Cancelled', CURDATE() - INTERVAL 10 DAY,  CURDATE() + INTERVAL 20 DAY,  NOW() - INTERVAL 10 DAY,  NOW() - INTERVAL 1 DAY),
    (7,  7,  2,  'Cancelled', CURDATE() - INTERVAL 18 DAY,  CURDATE() - INTERVAL 11 DAY,  NOW() - INTERVAL 18 DAY,  NOW() - INTERVAL 3 DAY),

    -- Active subscriptions created older than 30 days
    (8,  8,  7,  'Active',    CURDATE() - INTERVAL 45 DAY,  CURDATE() + INTERVAL 45 DAY,  NOW() - INTERVAL 45 DAY,  NOW() - INTERVAL 45 DAY),
    (9,  9,  8,  'Active',    CURDATE() - INTERVAL 75 DAY,  CURDATE() + INTERVAL 105 DAY, NOW() - INTERVAL 75 DAY,  NOW() - INTERVAL 75 DAY),
    (10, 10, 9,  'Active',    CURDATE() - INTERVAL 120 DAY, CURDATE() + INTERVAL 245 DAY, NOW() - INTERVAL 120 DAY, NOW() - INTERVAL 120 DAY),

    -- Expired subscriptions (historical / past plans)
    (11, 11, 11, 'Expired',   CURDATE() - INTERVAL 60 DAY,  CURDATE() - INTERVAL 30 DAY,  NOW() - INTERVAL 60 DAY,  NOW() - INTERVAL 30 DAY),
    (12, 12, 12, 'Expired',   CURDATE() - INTERVAL 150 DAY, CURDATE() - INTERVAL 90 DAY,  NOW() - INTERVAL 150 DAY, NOW() - INTERVAL 90 DAY),
    (13, 1,  1,  'Expired',   CURDATE() - INTERVAL 40 DAY,  CURDATE() - INTERVAL 39 DAY,  NOW() - INTERVAL 40 DAY,  NOW() - INTERVAL 39 DAY);

-- ----------------------------------------------------------------------------
-- Membership Subscriptions Dummy Seed Data
-- ----------------------------------------------------------------------------
INSERT INTO membership_subscriptions (id, member_id, plan_id, status, start_date, end_date, created_at, updated_at)
VALUES
    -- Active subscriptions created within the past 30 days
    (1,  1,  3,  'Active',    CURDATE() - INTERVAL 2 DAY,   CURDATE() + INTERVAL 28 DAY,  NOW() - INTERVAL 2 DAY,   NOW() - INTERVAL 2 DAY),
    (2,  2,  7,  'Active',    CURDATE() - INTERVAL 5 DAY,   CURDATE() + INTERVAL 85 DAY,  NOW() - INTERVAL 5 DAY,   NOW() - INTERVAL 5 DAY),
    (3,  3,  4,  'Active',    CURDATE() - INTERVAL 12 DAY,  CURDATE() + INTERVAL 18 DAY,  NOW() - INTERVAL 12 DAY,  NOW() - INTERVAL 12 DAY),
    (4,  4,  8,  'Active',    CURDATE() - INTERVAL 20 DAY,  CURDATE() + INTERVAL 160 DAY, NOW() - INTERVAL 20 DAY,  NOW() - INTERVAL 20 DAY),
    (5,  5,  3,  'Active',    CURDATE() - INTERVAL 28 DAY,  CURDATE() + INTERVAL 2 DAY,   NOW() - INTERVAL 28 DAY,  NOW() - INTERVAL 28 DAY),

    -- Cancelled subscriptions
    (6,  6,  3,  'Cancelled', CURDATE() - INTERVAL 10 DAY,  CURDATE() + INTERVAL 20 DAY,  NOW() - INTERVAL 10 DAY,  NOW() - INTERVAL 1 DAY),
    (7,  7,  2,  'Cancelled', CURDATE() - INTERVAL 18 DAY,  CURDATE() - INTERVAL 11 DAY,  NOW() - INTERVAL 18 DAY,  NOW() - INTERVAL 3 DAY),

    -- Active subscriptions created older than 30 days
    (8,  8,  7,  'Active',    CURDATE() - INTERVAL 45 DAY,  CURDATE() + INTERVAL 45 DAY,  NOW() - INTERVAL 45 DAY,  NOW() - INTERVAL 45 DAY),
    (9,  9,  8,  'Active',    CURDATE() - INTERVAL 75 DAY,  CURDATE() + INTERVAL 105 DAY, NOW() - INTERVAL 75 DAY,  NOW() - INTERVAL 75 DAY),
    (10, 10, 9,  'Active',    CURDATE() - INTERVAL 120 DAY, CURDATE() + INTERVAL 245 DAY, NOW() - INTERVAL 120 DAY, NOW() - INTERVAL 120 DAY),

    -- Expired subscriptions (historical / past plans)
    (11, 11, 11, 'Expired',   CURDATE() - INTERVAL 60 DAY,  CURDATE() - INTERVAL 30 DAY,  NOW() - INTERVAL 60 DAY,  NOW() - INTERVAL 30 DAY),
    (12, 12, 12, 'Expired',   CURDATE() - INTERVAL 150 DAY, CURDATE() - INTERVAL 90 DAY,  NOW() - INTERVAL 150 DAY, NOW() - INTERVAL 90 DAY),
    (13, 1,  1,  'Expired',   CURDATE() - INTERVAL 40 DAY,  CURDATE() - INTERVAL 39 DAY,  NOW() - INTERVAL 40 DAY,  NOW() - INTERVAL 39 DAY);

-- ----------------------------------------------------------------------------
-- Member Attendance Dummy Seed Data
-- ----------------------------------------------------------------------------
INSERT INTO member_attendance (id, member_id, check_in_time, check_out_time, created_at)
VALUES
    -- Completed sessions across the past 30 days (populates 30-Day Daily Avg & History)
    (1, 1, NOW() - INTERVAL 14 DAY - INTERVAL 90 MINUTE, NOW() - INTERVAL 14 DAY, NOW() - INTERVAL 14 DAY - INTERVAL 90 MINUTE),
    (2, 2, NOW() - INTERVAL 10 DAY - INTERVAL 75 MINUTE, NOW() - INTERVAL 10 DAY, NOW() - INTERVAL 10 DAY - INTERVAL 75 MINUTE),
    (3, 3, NOW() - INTERVAL 7 DAY - INTERVAL 60 MINUTE,  NOW() - INTERVAL 7 DAY,  NOW() - INTERVAL 7 DAY - INTERVAL 60 MINUTE),
    (4, 1, NOW() - INTERVAL 5 DAY - INTERVAL 80 MINUTE,  NOW() - INTERVAL 5 DAY,  NOW() - INTERVAL 5 DAY - INTERVAL 80 MINUTE),
    (5, 4, NOW() - INTERVAL 3 DAY - INTERVAL 110 MINUTE, NOW() - INTERVAL 3 DAY,  NOW() - INTERVAL 3 DAY - INTERVAL 110 MINUTE),
    (6, 5, NOW() - INTERVAL 2 DAY - INTERVAL 65 MINUTE,  NOW() - INTERVAL 2 DAY,  NOW() - INTERVAL 2 DAY - INTERVAL 65 MINUTE),
    (7, 8, NOW() - INTERVAL 1 DAY - INTERVAL 50 MINUTE,  NOW() - INTERVAL 1 DAY,  NOW() - INTERVAL 1 DAY - INTERVAL 50 MINUTE),

    -- Completed session today (counts toward "Completed Today" on Terminal)
    (8, 2, NOW() - INTERVAL 3 HOUR, NOW() - INTERVAL 2 HOUR, NOW() - INTERVAL 3 HOUR),

    -- Currently checked-in open sessions (check_out_time IS NULL -> tests Open Session Lock)
    (9,  1, NOW() - INTERVAL 35 MINUTE, NULL, NOW() - INTERVAL 35 MINUTE),
    (10, 3, NOW() - INTERVAL 15 MINUTE, NULL, NOW() - INTERVAL 15 MINUTE);

-- ----------------------------------------------------------------------------
-- Class Bookings Dummy Seed Data
-- ----------------------------------------------------------------------------
INSERT INTO bookings (id, class_id, member_id, status, created_at, updated_at)
VALUES
    -- Pending bookings within the past 30 days (tests "Pending (Past 30 Days)" filter)
    (1, 1, 1, 'Pending',   NOW() - INTERVAL 2 DAY,  NOW() - INTERVAL 2 DAY),
    (2, 2, 4, 'Pending',   NOW() - INTERVAL 5 DAY,  NOW() - INTERVAL 5 DAY),
    (3, 7, 5, 'Pending',   NOW() - INTERVAL 1 DAY,  NOW() - INTERVAL 1 DAY),

    -- Confirmed bookings across scheduled classes
    (4, 1, 2, 'Confirmed', NOW() - INTERVAL 4 DAY,  NOW() - INTERVAL 3 DAY),
    (5, 2, 3, 'Confirmed', NOW() - INTERVAL 6 DAY,  NOW() - INTERVAL 4 DAY),
    (6, 4, 8, 'Confirmed', NOW() - INTERVAL 3 DAY,  NOW() - INTERVAL 2 DAY),
    (7, 8, 9, 'Confirmed', NOW() - INTERVAL 2 DAY,  NOW() - INTERVAL 1 DAY),

    -- Attended booking
    (8, 5, 10,'Attended',  NOW() - INTERVAL 8 DAY,  NOW() - INTERVAL 2 DAY),

    -- Canceled bookings (soft-deleted; releases seat and allows re-booking same class)
    (9,  1, 10,'Canceled', NOW() - INTERVAL 7 DAY,  NOW() - INTERVAL 6 DAY),
    (10, 3, 2, 'Canceled', NOW() - INTERVAL 5 DAY,  NOW() - INTERVAL 4 DAY);

SET FOREIGN_KEY_CHECKS = 1;

TRUNCATE TABLE payments;
INSERT INTO payments (id, member_id, subscription_id, booking_id, reference_no, amount, payment_method, is_refunded, refunded_at, created_at)
VALUES
    -- 1. [PASS] Standard recent subscription payment via GCash (Day 2)
    (1,  1,  1,    NULL, 'GCASH-202611-1001', 1200.50, 'gcash', FALSE, NULL, 
     NOW() - INTERVAL 2 DAY),
    -- 2. [FAIL: Method] Subscription within 30 days, but paid via CASH (Tests payment_method filter)
    (2,  2,  2,    NULL, 'CASH-REC-202611-001', 4999.00, 'cash',  FALSE, NULL, 
     NOW() - INTERVAL 5 DAY),
    -- 3. [PASS] Mid-period subscription payment via GCash (Day 12)
    (3,  3,  3,    NULL, 'GCASH-202611-1002', 1450.00, 'gcash', FALSE, NULL, 
     NOW() - INTERVAL 12 DAY),
    -- 4. [PASS] High-value plan payment via GCash (Day 20, ₱8,999.00)
    (4,  4,  4,    NULL, 'GCASH-202611-1003', 8999.00, 'gcash', FALSE, NULL, 
     NOW() - INTERVAL 20 DAY),
    -- 5. [PASS] Boundary test: Day 28 of 30-day window via GCash (Tests cutoff inclusion)
    (5,  5,  5,    NULL, 'GCASH-202611-1004', 1200.50, 'gcash', FALSE, NULL, 
     NOW() - INTERVAL 28 DAY),
    -- 6. [PASS / REFUND TEST] GCash sub within 30 days, but marked REFUNDED (refunded_at >= created_at)
    -- Tests if your report separates gross vs net revenue or displays a "Refunded" tag
    (6,  6,  6,    NULL, 'GCASH-202611-1005', 1200.50, 'gcash', TRUE,  NOW() - INTERVAL 1 DAY, 
     NOW() - INTERVAL 10 DAY),
    -- 7. [FAIL: Date] GCash subscription, but created 45 days ago (Tests date range exclusion)
    (7,  8,  8,    NULL, 'GCASH-202610-1006', 4999.00, 'gcash', FALSE, NULL, 
     NOW() - INTERVAL 45 DAY),
    -- 8. [FAIL: Date & Method] Paid via CASH, 75 days ago (Dual negative test)
    (8,  9,  9,    NULL, 'CASH-REC-202609-002', 8999.00, 'cash',  FALSE, NULL, 
     NOW() - INTERVAL 75 DAY),
    -- 9. [FAIL: Source] Recent GCash payment, but for a CLASS BOOKING (subscription_id IS NULL)
    -- Verifies bookings do not leak into subscription reports
    (9,  1,  NULL, 1,    'GCASH-202611-1007', 350.00,  'gcash', FALSE, NULL, 
     NOW() - INTERVAL 3 DAY),
    -- 10. [FAIL: Source & Method] Cash payment for a CLASS BOOKING
    (10, 2,  NULL, 2,    'CASH-REC-202611-003', 500.00,  'cash',  FALSE, NULL, 
     NOW() - INTERVAL 7 DAY);
    
