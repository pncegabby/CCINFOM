SET FOREIGN_KEY_CHECKS = 0;

TRUNCATE TABLE membership_plans;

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
TRUNCATE TABLE members;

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

SET FOREIGN_KEY_CHECKS = 1;