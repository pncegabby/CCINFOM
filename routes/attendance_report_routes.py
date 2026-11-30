
from calendar import month_name, monthrange
from datetime import date, timedelta

from flask import Blueprint, abort, render_template, request
from sqlalchemy import text
from db.db_connection import engine

attendance_report_bp = Blueprint(
    'attendance_report', __name__,
    url_prefix='/reports/attendance'
)


def hour_label(hour):
    clock_hour = hour % 12 or 12
    period = 'AM' if hour < 12 else 'PM'
    return f'{clock_hour}:00 {period}'


@attendance_report_bp.route('/')
def attendance_report():
    today = date.today()

    try:
        period = request.args.get('period')

        if period:
            year_text, month_text = period.split('-')
            year = int(year_text)
            month = int(month_text)
        else:
            month = int(request.args.get('month', today.month))
            year = int(request.args.get('year', today.year))

    except (TypeError, ValueError):
        abort(400, description='Month and year must be valid.')

    if month not in range(1, 13) or not (1900 <= year <= 2100):
        abort(400, description='Please choose a valid month and year.')

    start_date = date(year, month, 1)

    if month == 12:
        next_month = date(year + 1, 1, 1)
    else:
        next_month = date(year, month + 1, 1)

    days_in_month = monthrange(year, month)[1]

    parameters = {
        'start_date': start_date,
        'next_month': next_month
    }

    # Count each member only once per day.
    daily_query = text("""
        SELECT
            DATE(a.check_in_time) AS visit_date,
            COUNT(DISTINCT a.member_id) AS unique_members
        FROM member_attendance AS a
        INNER JOIN members AS m
            ON m.id = a.member_id
        WHERE a.check_in_time >= :start_date
          AND a.check_in_time < :next_month
        GROUP BY DATE(a.check_in_time)
        ORDER BY visit_date
    """)

    # Count every visit for each hour.
    hourly_query = text("""
        SELECT
            HOUR(a.check_in_time) AS check_in_hour,
            COUNT(*) AS check_in_count
        FROM member_attendance AS a
        INNER JOIN members AS m
            ON m.id = a.member_id
        WHERE a.check_in_time >= :start_date
          AND a.check_in_time < :next_month
        GROUP BY HOUR(a.check_in_time)
        ORDER BY check_in_count DESC, check_in_hour ASC
    """)

    with engine.connect() as connection:
        daily_results = connection.execute(
            daily_query, parameters
        ).mappings().all()

        hourly_results = connection.execute(
            hourly_query, parameters
        ).mappings().all()

    counts_by_date = {
        row['visit_date']: int(row['unique_members'])
        for row in daily_results
    }

    # Include calendar dates with zero attendance.
    daily_rows = [
        {
            'visit_date': start_date + timedelta(days=offset),
            'unique_members': counts_by_date.get(
                start_date + timedelta(days=offset), 0
            )
        }
        for offset in range(days_in_month)
    ]

    total_daily_members = sum(
        row['unique_members'] for row in daily_rows
    )

    daily_average = total_daily_members / days_in_month

    highest_count = (
        int(hourly_results[0]['check_in_count'])
        if hourly_results else 0
    )

    # Include all hours tied for the highest count.
    peak_hours = [
        {
            'label':
                f"{hour_label(int(row['check_in_hour']))}–"
                f"{hour_label((int(row['check_in_hour']) + 1) % 24)}",
            'check_in_count': int(row['check_in_count'])
        }
        for row in hourly_results
        if int(row['check_in_count']) == highest_count
    ]

    total_check_ins = sum(
        int(row['check_in_count']) for row in hourly_results
    )
    
    return render_template(
        'reports/att_rep.html',
        months=list(enumerate(month_name))[1:],
        period=f'{year:04d}-{month:02d}',
        month=month,
        year=year,
        month_title=f'{month_name[month]} {year}',
        daily_average=daily_average,
        total_daily_members=total_daily_members,
        total_check_ins=total_check_ins,
        peak_hours=peak_hours,
        daily_rows=daily_rows,
        days_in_month=days_in_month
    )
