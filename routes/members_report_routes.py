from calendar import month_name, monthrange
from datetime import date
from flask import Blueprint, render_template, request
from sqlalchemy import text
from db.db_connection import engine
from db.member_sync import expire_overdue_subscriptions

members_report_bp = Blueprint(
    'members_report',
    __name__,
    url_prefix='/reports/members',
    template_folder='templates'
)


@members_report_bp.route('/')
def list_members_report():
    """
    Generate and display the Monthly New Active Members & Total Check-Ins Report.

    Business Rules:
    - Target: Total number of 'new active members' with their total check-ins for a given Month and Year.
    - 'New': Member's created_at is within the past 30 days (or within 30 days of the report month).
    - 'Active': There exists a corresponding non-cancelled subscription record with start_date <= [Month End]
      and end_date >= [Month Start] that has been paid in full (sum of unrefunded payments >= plan fee),
      allowing historical months to include subscriptions that have since expired.
    - 'Check-Ins': Total count of attendance check-ins recorded for each qualifying member within the given Month and Year.

    Query parameters:
    - period (str): Month and Year in 'YYYY-MM' format (e.g. '2026-11').
                    Defaults to the current Month and Year if omitted or invalid.
    """
    today = date.today()
    period = request.args.get('period', '').strip()

    try:
        if period:
            parts = period.split('-')
            year = int(parts[0])
            month = int(parts[1])
            if not (1 <= month <= 12 and 1900 <= year <= 2100):
                raise ValueError
        else:
            year, month = today.year, today.month
            period = f"{year:04d}-{month:02d}"
    except (ValueError, IndexError, TypeError):
        year, month = today.year, today.month
        period = f"{year:04d}-{month:02d}"

    days_in_month = monthrange(year, month)[1]
    month_start = date(year, month, 1)
    month_end = date(year, month, days_in_month)
    next_month = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)

    query = text("""
        SELECT 
            m.id,
            m.fullname,
            m.email,
            m.phone_no,
            m.created_at,
            MAX(mp.name) AS active_plan,
            COUNT(DISTINCT a.id) AS check_in_count
        FROM members m
        JOIN membership_subscriptions ms 
            ON ms.member_id = m.id
        JOIN plan_details pd
            ON ms.plan_detail_id = pd.id
        JOIN membership_plans mp 
            ON pd.plan_id = mp.id
        LEFT JOIN member_attendance a 
            ON a.member_id = m.id
           AND a.check_in_time >= :month_start
           AND a.check_in_time < :next_month
        WHERE m.created_at >= DATE_SUB(:month_end, INTERVAL 30 DAY)
          AND m.created_at < :next_month
          AND ms.start_date <= :month_end
          AND ms.end_date >= :month_start
          AND ms.status != 'Cancelled'
          AND COALESCE((
              SELECT SUM(p.amount)
              FROM payments p
              WHERE p.subscription_id = ms.id
                AND p.is_refunded = FALSE
          ), 0) >= pd.fee
        GROUP BY m.id, m.fullname, m.email, m.phone_no, m.created_at
        ORDER BY m.created_at DESC, m.fullname ASC
    """)

    with engine.begin() as connection:
        expire_overdue_subscriptions(connection)
        members_list = connection.execute(query, {
            'month_start': month_start,
            'month_end': month_end,
            'next_month': next_month
        }).fetchall()

    month_title = f"{month_name[month]} {year}"
    total_members = len(members_list)
    total_check_ins = sum(int(row.check_in_count or 0) for row in members_list)

    return render_template(
        'reports/members_report.html',
        members=members_list,
        total_members=total_members,
        total_check_ins=total_check_ins,
        period=period,
        month_title=month_title,
        year=year,
        month=month
    )
