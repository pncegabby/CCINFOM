from calendar import month_name
from datetime import date
from flask import Blueprint, render_template, request
from sqlalchemy import text
from db.db_connection import engine
from db.member_sync import expire_overdue_subscriptions

subscriptions_report_bp = Blueprint(
    'subscriptions_report',
    __name__,
    url_prefix='/reports/subscriptions',
    template_folder='templates'
)


@subscriptions_report_bp.route('/')
def list_subscriptions_report():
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

    start_date = date(year, month, 1)
    if month == 12:
        next_month = date(year + 1, 1, 1)
    else:
        next_month = date(year, month + 1, 1)

    query = text("""
        SELECT 
            ms.id,
            m.fullname,
            m.email,
            m.phone_no,
            mp.name AS plan_name,
            ms.start_date,
            ms.end_date,
            ms.status
        FROM membership_subscriptions ms
        JOIN members m ON ms.member_id = m.id
        JOIN plan_details pd ON ms.plan_detail_id = pd.id
        JOIN membership_plans mp ON pd.plan_id = mp.id
        WHERE ms.end_date >= :start_date 
          AND ms.end_date < :next_month
          AND ms.status != 'Cancelled'
        ORDER BY ms.end_date ASC, m.fullname ASC
    """)

    with engine.begin() as connection:
        expire_overdue_subscriptions(connection)
        subscriptions = connection.execute(query, {
            'start_date': start_date,
            'next_month': next_month
        }).fetchall()

    month_title = f"{month_name[month]} {year}"
    total_count = len(subscriptions)

    return render_template(
        'reports/subscriptions_report.html',
        subscriptions=subscriptions,
        total_count=total_count,
        period=period,
        month_title=month_title,
        year=year,
        month=month
    )
