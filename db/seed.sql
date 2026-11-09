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