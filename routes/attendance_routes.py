from datetime import datetime
from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from db.db_connection import engine

attendance_bp = Blueprint(
    "attendance",
    __name__,
    url_prefix="/attendance",
)


def _parse_datetime_local(raw_value):
    """Parse HTML datetime-local ('YYYY-MM-DDTHH:MM') into a datetime object."""
    if not raw_value:
        return None
    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(raw_value.strip(), fmt)
        except ValueError:
            continue
    return None


@attendance_bp.route("/", endpoint="list_attendance")
@attendance_bp.route("/terminal")
def terminal():
    """Check-in terminal showing active open sessions, open session lock, and 30-day avg."""
    with engine.connect() as conn:
        # 1. Open sessions currently on the gym floor (check_out_time IS NULL)
        open_sessions = conn.execute(
            text("""
                SELECT a.id,
                       a.member_id,
                       a.check_in_time,
                       a.created_at,
                       m.fullname,
                       m.email,
                       TIMESTAMPDIFF(MINUTE, a.check_in_time, NOW()) AS elapsed_minutes,
                       EXISTS(
                           SELECT 1
                           FROM membership_subscriptions s
                           WHERE s.member_id = m.id
                             AND s.status = 'Active'
                             AND s.start_date <= CURDATE()
                             AND s.end_date >= CURDATE()
                       ) AS has_active_subscription
                FROM member_attendance a
                JOIN members m ON a.member_id = m.id
                WHERE a.check_out_time IS NULL
                ORDER BY a.check_in_time DESC
            """)
        ).mappings().all()

        # 2. All Active members with their current open-session lock status
        members = conn.execute(
            text("""
                SELECT m.id,
                       m.fullname,
                       m.email,
                       open_att.id AS open_attendance_id,
                       open_att.check_in_time AS open_check_in_time,
                       EXISTS(
                           SELECT 1
                           FROM membership_subscriptions s
                           WHERE s.member_id = m.id
                             AND s.status = 'Active'
                             AND s.start_date <= CURDATE()
                             AND s.end_date >= CURDATE()
                       ) AS has_active_subscription
                FROM members m
                LEFT JOIN member_attendance open_att
                  ON open_att.member_id = m.id
                 AND open_att.check_out_time IS NULL
                WHERE m.member_status = 'Active'
                ORDER BY m.fullname ASC
            """)
        ).mappings().all()

        # 3. Quick terminal KPI metrics for today + 30-day daily average
        today_stats = conn.execute(
            text("""
                SELECT COUNT(*) AS total_today,
                       SUM(CASE WHEN check_out_time IS NOT NULL THEN 1 ELSE 0 END) AS completed_today
                FROM member_attendance
                WHERE DATE(check_in_time) = CURDATE()
            """)
        ).mappings().first() or {"total_today": 0, "completed_today": 0}

        avg_row = conn.execute(
            text("""
                SELECT COALESCE(SUM(daily_unique), 0) AS total_member_days_30d,
                       ROUND(COALESCE(SUM(daily_unique), 0) / 30.0, 2) AS avg_daily_30d
                FROM (
                    SELECT DATE(check_in_time) AS visit_day,
                           COUNT(DISTINCT member_id) AS daily_unique
                    FROM member_attendance
                    WHERE DATE(check_in_time) >= DATE_SUB(CURDATE(), INTERVAL 29 DAY)
                      AND DATE(check_in_time) <= CURDATE()
                    GROUP BY DATE(check_in_time)
                ) AS daily_counts
            """)
        ).mappings().first() or {"total_member_days_30d": 0, "avg_daily_30d": 0}

    return render_template(
        "attendance/terminal.html",
        section="Customers",
        page="Attendance",
        open_sessions=open_sessions,
        members=members,
        stats={
            "open_count": len(open_sessions),
            "total_today": today_stats["total_today"] or 0,
            "completed_today": today_stats["completed_today"] or 0,
            "avg_daily_30d": float(avg_row["avg_daily_30d"] or 0),
        },
    )


@attendance_bp.route("/check-in", methods=["POST"])
def check_in():
    """Add an attendance record (member_id, check_in_time) with open session lock."""
    raw_member_id = request.form.get("member_id", "").strip()
    raw_check_in = request.form.get("check_in_time", "").strip()

    if not raw_member_id.isdigit():
        flash("Please select a valid member before checking in.", "error")
        return redirect(url_for("attendance.terminal"))

    custom_check_in = None
    if raw_check_in:
        custom_check_in = _parse_datetime_local(raw_check_in)
        if custom_check_in is None:
            flash("Invalid check-in date/time format.", "error")
            return redirect(url_for("attendance.terminal"))

    member_id = int(raw_member_id)

    try:
        with engine.begin() as conn:
            member = conn.execute(
                text("""
                    SELECT m.id, m.fullname, m.member_status,
                           EXISTS(
                               SELECT 1
                               FROM membership_subscriptions s
                               WHERE s.member_id = m.id
                                 AND s.status = 'Active'
                                 AND s.start_date <= CURDATE()
                                 AND s.end_date >= CURDATE()
                           ) AS has_active_subscription
                    FROM members m
                    WHERE m.id = :member_id
                """),
                {"member_id": member_id},
            ).mappings().first()

            if not member:
                flash("Selected member does not exist.", "error")
                return redirect(url_for("attendance.terminal"))

            if member["member_status"] != "Active":
                flash(
                    f"{member['fullname']} is Inactive and cannot check in.",
                    "error",
                )
                return redirect(url_for("attendance.terminal"))

            # Open session lock: member cannot check in while an open row exists
            existing_open = conn.execute(
                text("""
                    SELECT id, check_in_time
                    FROM member_attendance
                    WHERE member_id = :member_id AND check_out_time IS NULL
                    LIMIT 1
                """),
                {"member_id": member_id},
            ).mappings().first()

            if existing_open:
                checked_in_str = existing_open["check_in_time"].strftime("%b %d, %Y %I:%M %p")
                flash(
                    f"Open session lock: {member['fullname']} is already "
                    f"checked in (since {checked_in_str}). Record check-out first.",
                    "warning",
                )
                return redirect(url_for("attendance.terminal"))

            if custom_check_in is not None:
                conn.execute(
                    text("""
                        INSERT INTO member_attendance (member_id, check_in_time)
                        VALUES (:member_id, :check_in_time)
                    """),
                    {"member_id": member_id, "check_in_time": custom_check_in},
                )
            else:
                conn.execute(
                    text("""
                        INSERT INTO member_attendance (member_id, check_in_time)
                        VALUES (:member_id, NOW())
                    """),
                    {"member_id": member_id},
                )

            if member["has_active_subscription"]:
                flash(f"Checked in {member['fullname']}. Session is now open.", "success")
            else:
                flash(
                    f"Checked in {member['fullname']} (Note: no active subscription on file).",
                    "warning",
                )

    except IntegrityError:
        flash(
            "Open session lock: this member already has an active open session.",
            "warning",
        )

    return redirect(url_for("attendance.terminal"))


def _redirect_after_checkout(next_view, attendance_id):
    """Redirect to the originating attendance view after a check-out attempt."""
    if next_view == "history":
        return redirect(url_for("attendance.history"))
    if next_view == "view":
        return redirect(url_for("attendance.view_record", attendance_id=attendance_id))
    return redirect(url_for("attendance.terminal"))


@attendance_bp.route("/check-out/<int:attendance_id>", methods=["POST"])
def check_out(attendance_id):
    """Update an existing attendance record to stamp check_out_time (> check_in_time)."""
    next_view = request.form.get("next", "terminal")
    raw_check_out = request.form.get("check_out_time", "").strip()

    custom_check_out = None
    if raw_check_out:
        custom_check_out = _parse_datetime_local(raw_check_out)
        if custom_check_out is None:
            flash("Invalid check-out date/time format.", "error")
            return _redirect_after_checkout(next_view, attendance_id)

    with engine.begin() as conn:
        session = conn.execute(
            text("""
                SELECT a.id, a.check_in_time, a.check_out_time, m.fullname
                FROM member_attendance a
                JOIN members m ON a.member_id = m.id
                WHERE a.id = :attendance_id
            """),
            {"attendance_id": attendance_id},
        ).mappings().first()

        if not session:
            flash("Attendance record not found.", "error")
        elif session["check_out_time"] is not None:
            flash(
                f"Record #{attendance_id} for {session['fullname']} is already checked out.",
                "warning",
            )
        else:
            if custom_check_out is not None:
                if custom_check_out <= session["check_in_time"]:
                    flash(
                        "Check-out time must be strictly later than check-in time.",
                        "error",
                    )
                    return _redirect_after_checkout(next_view, attendance_id)

                conn.execute(
                    text("""
                        UPDATE member_attendance
                        SET check_out_time = :check_out_time
                        WHERE id = :attendance_id AND check_out_time IS NULL
                    """),
                    {"check_out_time": custom_check_out, "attendance_id": attendance_id},
                )
            else:
                # Ensure check_out_time > check_in_time even if check-in was within the same second
                conn.execute(
                    text("""
                        UPDATE member_attendance
                        SET check_out_time = IF(NOW() > check_in_time, NOW(), DATE_ADD(check_in_time, INTERVAL 1 MINUTE))
                        WHERE id = :attendance_id AND check_out_time IS NULL
                    """),
                    {"attendance_id": attendance_id},
                )

            dur = conn.execute(
                text("""
                    SELECT TIMESTAMPDIFF(MINUTE, check_in_time, check_out_time) AS duration_mins
                    FROM member_attendance
                    WHERE id = :attendance_id
                """),
                {"attendance_id": attendance_id},
            ).mappings().first()

            mins = dur["duration_mins"] if dur and dur["duration_mins"] is not None else 0
            flash(
                f"Checked out {session['fullname']} ({mins} min session).",
                "success",
            )

    return _redirect_after_checkout(next_view, attendance_id)


@attendance_bp.route("/<int:attendance_id>/delete", methods=["POST"])
def delete_record(attendance_id):
    """Hard-delete an attendance row (only for fixing mistaken entries)."""
    with engine.begin() as conn:
        record = conn.execute(
            text("""
                SELECT a.id, m.fullname
                FROM member_attendance a
                JOIN members m ON a.member_id = m.id
                WHERE a.id = :attendance_id
            """),
            {"attendance_id": attendance_id},
        ).mappings().first()

        if not record:
            flash("Attendance record not found.", "error")
        else:
            conn.execute(
                text("DELETE FROM member_attendance WHERE id = :attendance_id"),
                {"attendance_id": attendance_id},
            )
            flash(
                f"Deleted mistaken attendance record #{attendance_id} ({record['fullname']}).",
                "success",
            )
    return redirect(url_for("attendance.history"))


def _fetch_history_context(selected_id=None):
    """Shared query helper for attendance history list, filters, 30-day average, and single record view."""
    q = request.args.get("q", "").strip()
    raw_member_id = request.args.get("member_id", "").strip()
    status = request.args.get("status", "all").strip().lower()
    date_from = request.args.get("date_from", "").strip()
    date_to = request.args.get("date_to", "").strip()
    view_mode = request.args.get("view", "").strip().lower()

    conditions = []
    params = {}

    if q:
        conditions.append("(m.fullname LIKE :q OR m.email LIKE :q)")
        params["q"] = f"%{q}%"

    if raw_member_id.isdigit():
        conditions.append("a.member_id = :member_id")
        params["member_id"] = int(raw_member_id)

    if status == "open":
        conditions.append("a.check_out_time IS NULL")
    elif status == "closed":
        conditions.append("a.check_out_time IS NOT NULL")

    if view_mode == "avg_30d" and not date_from and not date_to:
        conditions.append("DATE(a.check_in_time) >= DATE_SUB(CURDATE(), INTERVAL 29 DAY)")
        conditions.append("DATE(a.check_in_time) <= CURDATE()")

    start_d = None
    end_d = None
    try:
        if date_from:
            start_d = datetime.strptime(date_from, "%Y-%m-%d").date()
        if date_to:
            end_d = datetime.strptime(date_to, "%Y-%m-%d").date()
    except ValueError:
        flash("Invalid date format. Please use YYYY-MM-DD.", "error")
        date_from = ""
        date_to = ""
        start_d = None
        end_d = None

    if start_d and end_d and end_d < start_d:
        flash("'Date To' must be on or after 'Date From'.", "error")
        date_from = ""
        date_to = ""

    if date_from:
        conditions.append("DATE(a.check_in_time) >= :date_from")
        params["date_from"] = date_from

    if date_to:
        conditions.append("DATE(a.check_in_time) <= :date_to")
        params["date_to"] = date_to

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    with engine.connect() as conn:
        records = conn.execute(
            text(f"""
                SELECT a.id,
                       a.member_id,
                       a.check_in_time,
                       a.check_out_time,
                       a.created_at,
                       m.fullname,
                       m.email,
                       m.member_status,
                       TIMESTAMPDIFF(MINUTE, a.check_in_time, COALESCE(a.check_out_time, NOW())) AS duration_minutes
                FROM member_attendance a
                JOIN members m ON a.member_id = m.id
                {where_clause}
                ORDER BY (a.check_out_time IS NULL) DESC, a.check_in_time DESC
            """),
            params,
        ).mappings().all()

        member_options = conn.execute(
            text("SELECT id, fullname, email FROM members ORDER BY fullname ASC")
        ).mappings().all()

        # Proposal View with Filter: past 30 days unique members per day / 30
        daily_30d = conn.execute(
            text("""
                SELECT DATE(check_in_time) AS visit_day,
                       COUNT(DISTINCT member_id) AS unique_members,
                       COUNT(*) AS total_checkins
                FROM member_attendance
                WHERE DATE(check_in_time) >= DATE_SUB(CURDATE(), INTERVAL 29 DAY)
                  AND DATE(check_in_time) <= CURDATE()
                GROUP BY DATE(check_in_time)
                ORDER BY visit_day DESC
            """)
        ).mappings().all()

        selected_record = None
        if selected_id is not None:
            selected_record = conn.execute(
                text("""
                    SELECT a.id,
                           a.member_id,
                           a.check_in_time,
                           a.check_out_time,
                           a.created_at,
                           m.fullname,
                           m.email,
                           m.phone_no,
                           m.member_status,
                           TIMESTAMPDIFF(MINUTE, a.check_in_time, COALESCE(a.check_out_time, NOW())) AS duration_minutes
                    FROM member_attendance a
                    JOIN members m ON a.member_id = m.id
                    WHERE a.id = :selected_id
                """),
                {"selected_id": selected_id},
            ).mappings().first()

    total_unique_member_days = sum(row["unique_members"] for row in daily_30d)
    avg_daily_30d = round(total_unique_member_days / 30.0, 2)

    closed_durations = [
        r["duration_minutes"]
        for r in records
        if r["check_out_time"] is not None and r["duration_minutes"] is not None
    ]
    avg_duration = (
        round(sum(closed_durations) / len(closed_durations), 1)
        if closed_durations
        else 0
    )
    open_count = sum(1 for r in records if r["check_out_time"] is None)

    return {
        "records": records,
        "member_options": member_options,
        "daily_30d": daily_30d,
        "selected_record": selected_record,
        "filters": {
            "q": q,
            "member_id": raw_member_id,
            "status": status,
            "date_from": date_from,
            "date_to": date_to,
            "view": view_mode,
        },
        "summary": {
            "total": len(records),
            "open_count": open_count,
            "closed_count": len(records) - open_count,
            "avg_duration": avg_duration,
            "total_unique_member_days_30d": total_unique_member_days,
            "avg_daily_30d": avg_daily_30d,
        },
    }


@attendance_bp.route("/history")
def history():
    """Filterable attendance log by member_id, date range, status, and 30-day daily average view."""
    ctx = _fetch_history_context()
    subpage = "30-Day Daily Avg" if ctx["filters"]["view"] == "avg_30d" else "Attendance Logs"
    return render_template(
        "attendance/history.html",
        section="Customers",
        page="Attendance",
        subpage=subpage,
        subpage_url=url_for("attendance.terminal"),
        **ctx,
    )


@attendance_bp.route("/<int:attendance_id>")
def view_record(attendance_id):
    """View a specific attendance record by id."""
    ctx = _fetch_history_context(selected_id=attendance_id)
    if ctx["selected_record"] is None:
        flash(f"Attendance record #{attendance_id} not found.", "error")
        return redirect(url_for("attendance.history"))
    return render_template(
        "attendance/history.html",
        section="Customers",
        page="Attendance",
        subpage=f"Record #{attendance_id}",
        subpage_url=url_for("attendance.terminal"),
        **ctx,
    )