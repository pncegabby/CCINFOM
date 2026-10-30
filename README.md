# CCINFOM Fitness Database Application
Made with Python/Flask

## Project Folder Structure
```
CCINFOM/
├── app.py                             # Registers all feature blueprints
├── config.py                          # DB credentials, pool config, secret key
├── db/                                # Shared MySQL infrastructure
│   ├── db_connection.py               # Connection pool & cursor context manager
│   ├── schema.sql                     # Unified DDL with FKs, cascades & checks
│   └── seed.sql                       # >= 10 realistic test records per table
├── static/                            # Shared static UI assets (CSS, JS, logo)
│   ├── css/style.css
│   ├── js/main.js
│   └── img/AnimoFitnessLogo.png
├── templates/                         # Global base layouts
│   ├── base.html                      # Master layout (sidebar nav, flash alerts)
│   └── dashboard.html                 # Executive metrics & navigation hub
└── features/                          # SPLIT BY FEATURE (Matching Proposal Document)
    ├── members/                       # [Marco De Dios]
    │   ├── routes.py                  # members_bp: CRUD, soft-delete, 30-day active filter
    │   └── templates/members/         # list.html, form.html, view.html
    ├── subscriptions/                 # [Marco De Dios]
    │   ├── routes.py                  # subscriptions_bp: CRUD, cancel deactivation, paid filter
    │   └── templates/subscriptions/   # list.html, form.html
    ├── plans/                         # [Gabriel Prince Jerald S. Ponce]
    │   ├── routes.py                  # plans_bp: Metadata edit, price/duration versioning
    │   └── templates/plans/           # list.html, form.html, version_history.html
    ├── payments/                      # [Gabriel Prince Jerald S. Ponce]
    │   ├── routes.py                  # payments_bp: XOR charge validator, refund & delete rules
    │   └── templates/payments/        # list.html, form.html, receipt.html
    ├── staff/                         # [Kyle Lamano]
    │   ├── routes.py                  # staff_bp: CRUD, is_active soft-delete, >10k salary filter
    │   └── templates/staff/           # list.html, form.html
    ├── classes/                       # [Kyle Lamano]
    │   ├── routes.py                  # classes_bp: Scheduled classes, Room 1B / >1hr filter
    │   └── templates/classes/         # list.html, form.html
    ├── attendance/                    # [Craig Hing]
    │   ├── routes.py                  # attendance_bp: Check-in terminal, open session lock
    │   └── templates/attendance/      # terminal.html, history.html
    ├── bookings/                      # [Craig Hing]
    │   ├── routes.py                  # bookings_bp: Class enrollment, canceled soft-delete
    │   └── templates/bookings/        # list.html, form.html
    └── reports/                       # [Unified Reporting Hub]
        ├── routes.py                  # reports_bp: Month/Year selector & report dispatches
        └── templates/reports/         # members_rep.html, subs_rep.html, att_rep.html, staff_rep.html
```