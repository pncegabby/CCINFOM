from datetime import datetime
from flask import Blueprint, render_template, request
from sqlalchemy import text
from db.db_connection import engine

staff_report_bp = Blueprint(
    "staff_report",
    __name__,
    url_prefix="/reports/staff",
)


def _parse_period(raw_period):
    """Parse 'YYYY-MM' from <input type='month'> into (period_str, year, month, month_title)."""
    now = datetime.now()
    if raw_period:
        try:
            dt = datetime.strptime(raw_period.strip(), "%Y-%m")
            return dt.strftime("%Y-%m"), dt.year, dt.month, dt.strftime("%B %Y")
        except ValueError:
            pass
    return now.strftime("%Y-%m"), now.year, now.month, now.strftime("%B %Y")


@staff_report_bp.route("/")
def list_staff_report():
    """Staff report listing all staff, contact info, and scheduled classes for a Month/Year."""
    period, year, month, month_title = _parse_period(request.args.get("period", ""))

    with engine.connect() as conn:
        staff_list = conn.execute(
            text("""
                SELECT s.id,
                       s.fullname,
                       s.role,
                       s.email,
                       s.phone_no,
                       s.is_active,
                       COUNT(c.id) AS scheduled_classes_count
                FROM staff s
                LEFT JOIN classes c
                  ON c.trainer_id = s.id
                 AND c.is_active = 1
                 AND YEAR(c.starts_at) = :year
                 AND MONTH(c.starts_at) = :month
                GROUP BY s.id, s.fullname, s.role, s.email, s.phone_no, s.is_active
                ORDER BY scheduled_classes_count DESC, s.fullname ASC
            """),
            {"year": year, "month": month},
        ).mappings().all()

    trainers_with_classes = sum(
        1 for s in staff_list if s["scheduled_classes_count"] > 0
    )
    total_classes_scheduled = sum(
        s["scheduled_classes_count"] for s in staff_list
    )

    return render_template(
        "reports/staff_report.html",
        staff_list=staff_list,
        period=period,
        month_title=month_title,
        trainers_with_classes=trainers_with_classes,
        total_classes_scheduled=total_classes_scheduled,
        section="Reports", 
        page="Staff Report"
    )