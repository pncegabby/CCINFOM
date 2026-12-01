from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from db.db_connection import engine

bookings_bp = Blueprint(
    "bookings",
    __name__,
    url_prefix="/bookings",
)

VALID_STATUSES = ("Pending", "Confirmed", "Attended", "Canceled")
CREATE_STATUSES = ("Pending", "Confirmed")
ACTIVE_SEAT_STATUSES = ("Pending", "Confirmed", "Attended")


def _redirect_with_filters():
    """Redirect back to the bookings list preserving active search, status, class, and preset filters."""
    return redirect(url_for(
        "bookings.list_bookings",
        q=request.form.get("q") or None,
        status=request.form.get("filter_status") or None,
        class_id=request.form.get("filter_class_id") or None,
        filter=request.form.get("filter") or None,
    ))


def _load_form_options(conn):
    """Fetch Active members and scheduled classes with current seat counts."""
    members = conn.execute(
        text("""
            SELECT id, fullname, email
            FROM members
            WHERE member_status = 'Active'
            ORDER BY fullname ASC
        """)
    ).mappings().all()

    classes = conn.execute(
        text("""
            SELECT c.id,
                   c.title,
                   c.room_number,
                   c.starts_at,
                   c.ends_at,
                   c.capacity,
                   c.fee,
                   c.is_active,
                   s.fullname AS trainer_name,
                   COUNT(CASE WHEN b.status IN ('Pending', 'Confirmed', 'Attended') THEN 1 END) AS enrolled_count
            FROM classes c
            JOIN staff s ON c.trainer_id = s.id
            LEFT JOIN bookings b ON b.class_id = c.id
            GROUP BY c.id, c.title, c.room_number, c.starts_at, c.ends_at,
                     c.capacity, c.fee, c.is_active, s.fullname
            ORDER BY c.is_active DESC, c.starts_at ASC
        """)
    ).mappings().all()
    return members, classes


def _fetch_list_context(selected_id=None):
    """Shared query helper for bookings list, filters (including Pending past 30 days), and detail view."""
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "all").strip()
    raw_class_id = request.args.get("class_id", "").strip()
    preset = request.args.get("filter", "").strip().lower()

    conditions = []
    params = {}

    if preset == "pending_30d":
        status = "Pending"
        conditions.append("b.status = 'Pending'")
        conditions.append("b.created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)")
    elif status in VALID_STATUSES:
        conditions.append("b.status = :status")
        params["status"] = status

    if q:
        conditions.append(
            "(m.fullname LIKE :q OR m.email LIKE :q OR c.title LIKE :q)"
        )
        params["q"] = f"%{q}%"

    if raw_class_id.isdigit():
        conditions.append("b.class_id = :class_id")
        params["class_id"] = int(raw_class_id)

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    with engine.connect() as conn:
        bookings = conn.execute(
            text(f"""
                SELECT b.id,
                       b.class_id,
                       b.member_id,
                       b.status,
                       b.created_at,
                       b.updated_at,
                       m.fullname,
                       m.email,
                       m.phone_no,
                       c.title AS class_title,
                       c.room_number,
                       c.starts_at,
                       c.ends_at,
                       c.capacity,
                       c.fee,
                       c.is_active AS class_is_active,
                       s.fullname AS trainer_name,
                       (
                           SELECT COUNT(*)
                           FROM bookings b2
                           WHERE b2.class_id = c.id
                             AND b2.status IN ('Pending', 'Confirmed', 'Attended')
                       ) AS class_enrolled_count,
                       COALESCE((
                           SELECT SUM(p.amount)
                           FROM payments p
                           WHERE p.booking_id = b.id AND p.is_refunded = FALSE
                       ), 0) AS total_paid
                FROM bookings b
                JOIN members m ON b.member_id = m.id
                JOIN classes c ON b.class_id = c.id
                JOIN staff s ON c.trainer_id = s.id
                {where_clause}
                ORDER BY (b.status = 'Pending') DESC, (b.status = 'Confirmed') DESC, c.starts_at DESC, b.created_at DESC
            """),
            params,
        ).mappings().all()

        class_options = conn.execute(
            text("""
                SELECT id, title, room_number, starts_at
                FROM classes
                ORDER BY starts_at DESC
            """)
        ).mappings().all()

        selected_booking = None
        if selected_id is not None:
            selected_booking = conn.execute(
                text("""
                    SELECT b.id,
                           b.class_id,
                           b.member_id,
                           b.status,
                           b.created_at,
                           b.updated_at,
                           m.fullname,
                           m.email,
                           m.phone_no,
                           c.title AS class_title,
                           c.room_number,
                           c.starts_at,
                           c.ends_at,
                           c.capacity,
                           c.fee,
                           s.fullname AS trainer_name,
                           COALESCE((
                               SELECT SUM(p.amount)
                               FROM payments p
                               WHERE p.booking_id = b.id AND p.is_refunded = FALSE
                           ), 0) AS total_paid
                    FROM bookings b
                    JOIN members m ON b.member_id = m.id
                    JOIN classes c ON b.class_id = c.id
                    JOIN staff s ON c.trainer_id = s.id
                    WHERE b.id = :selected_id
                """),
                {"selected_id": selected_id},
            ).mappings().first()

        members, classes = _load_form_options(conn)
    counts = {
        "total": len(bookings),
        "pending": sum(1 for b in bookings if b["status"] == "Pending"),
        "confirmed": sum(1 for b in bookings if b["status"] == "Confirmed"),
        "attended": sum(1 for b in bookings if b["status"] == "Attended"),
        "canceled": sum(1 for b in bookings if b["status"] == "Canceled"),
    }

    return {
        "bookings": bookings,
        "class_options": class_options,
        "members": members,
        "classes": classes,
        "selected_booking": selected_booking,
        "counts": counts,
        "filters": {
            "q": q,
            "status": status,
            "class_id": raw_class_id,
            "filter": preset,
        },
    }


@bookings_bp.route("/")
def list_bookings():
    """List class enrollments with filters, including Pending in the past 30 days."""
    ctx = _fetch_list_context()
    return render_template("bookings/list.html", section="Management", page="Bookings", **ctx)


@bookings_bp.route("/<int:booking_id>")
def view_booking(booking_id):
    """View a specific class booking record by id."""
    ctx = _fetch_list_context(selected_id=booking_id)
    if ctx["selected_booking"] is None:
        flash(f"Booking #{booking_id} not found.", "danger")
        return redirect(url_for("bookings.list_bookings"))
    return render_template("bookings/list.html", section="Management", page="Bookings", **ctx)


@bookings_bp.route("/new", methods=["GET", "POST"])
def create_booking():
    """Add a new booking (class_id, member_id, status) with capacity and duplicate locks."""
    if request.method == "GET":
        with engine.connect() as conn:
            members, classes = _load_form_options(conn)
        return render_template(
            "bookings/form.html",
            booking=None,
            members=members,
            classes=classes,
            section="Management", 
            page="Bookings",
            form_data={"status": "Pending"},
        )

    raw_member_id = request.form.get("member_id", "").strip()
    raw_class_id = request.form.get("class_id", "").strip()
    status = request.form.get("status", "Pending").strip()
    form_data = {
        "member_id": raw_member_id,
        "class_id": raw_class_id,
        "status": status,
    }

    if not raw_member_id.isdigit() or not raw_class_id.isdigit() or status not in CREATE_STATUSES:
        flash("Please select a valid active member, class, and initial status.", "danger")
        with engine.connect() as conn:
            members, classes = _load_form_options(conn)
        return render_template(
            "bookings/form.html",
            booking=None,
            members=members,
            classes=classes,
            form_data=form_data,
        ), 400

    member_id = int(raw_member_id)
    class_id = int(raw_class_id)

    try:
        with engine.begin() as conn:
            member = conn.execute(
                text("SELECT id, fullname, member_status FROM members WHERE id = :member_id"),
                {"member_id": member_id},
            ).mappings().first()
            if not member or member["member_status"] != "Active":
                flash("Only Active members can be enrolled in a class.", "danger")
                return redirect(url_for("bookings.create_booking"))

            # Lock class row to prevent concurrent overbooking
            cls = conn.execute(
                text("""
                    SELECT id, title, capacity, is_active
                    FROM classes
                    WHERE id = :class_id
                    FOR UPDATE
                """),
                {"class_id": class_id},
            ).mappings().first()
            if not cls:
                flash("Selected class does not exist.", "danger")
                return redirect(url_for("bookings.create_booking"))

            if not cls["is_active"]:
                flash(f"Cannot enroll in '{cls['title']}' because that class is inactive.", "warning")
                return redirect(url_for("bookings.create_booking"))

            # Duplicate active enrollment check
            existing = conn.execute(
                text("""
                    SELECT id, status
                    FROM bookings
                    WHERE member_id = :member_id
                      AND class_id = :class_id
                      AND status IN ('Pending', 'Confirmed', 'Attended')
                    LIMIT 1
                """),
                {"member_id": member_id, "class_id": class_id},
            ).mappings().first()
            if existing:
                flash(
                    f"{member['fullname']} already has an active ({existing['status']}) booking for '{cls['title']}'.",
                    "warning",
                )
                return redirect(url_for("bookings.create_booking"))

            # Capacity check
            enrolled_row = conn.execute(
                text("""
                    SELECT COUNT(*) AS active_count
                    FROM bookings
                    WHERE class_id = :class_id
                      AND status IN ('Pending', 'Confirmed', 'Attended')
                """),
                {"class_id": class_id},
            ).mappings().first()
            enrolled = enrolled_row["active_count"]
            if enrolled >= cls["capacity"]:
                flash(
                    f"'{cls['title']}' is already at full capacity ({enrolled}/{cls['capacity']} seats filled).",
                    "danger",
                )
                return redirect(url_for("bookings.create_booking"))

            conn.execute(
                text("""
                    INSERT INTO bookings (class_id, member_id, status)
                    VALUES (:class_id, :member_id, :status)
                """),
                {"class_id": class_id, "member_id": member_id, "status": status},
            )
            flash(
                f"Created {status} booking for {member['fullname']} in '{cls['title']}'.",
                "success",
            )
            return _redirect_with_filters()

    except IntegrityError:
        flash(
            "Duplicate booking blocked: member is already actively enrolled in this class.",
            "warning",
        )
        return redirect(url_for("bookings.create_booking"))


@bookings_bp.route("/<int:booking_id>/edit", methods=["GET", "POST"])
def edit_booking(booking_id):
    """Update an existing booking's status (or class) while enforcing capacity and locks."""
    if request.method == "GET":
        with engine.connect() as conn:
            booking = conn.execute(
                text("""
                    SELECT b.*, m.fullname, m.email
                    FROM bookings b
                    JOIN members m ON b.member_id = m.id
                    WHERE b.id = :booking_id
                """),
                {"booking_id": booking_id},
            ).mappings().first()
            if not booking:
                flash("Booking not found.", "danger")
                return redirect(url_for("bookings.list_bookings"))
            members, classes = _load_form_options(conn)

        return render_template(
            "bookings/form.html",
            booking=booking,
            members=members,
            classes=classes,
            section="Management", 
            page="Bookings",
            form_data={},
        )

    raw_class_id = request.form.get("class_id", "").strip()
    new_status = request.form.get("status", "Pending").strip()

    if not raw_class_id.isdigit() or new_status not in VALID_STATUSES:
        flash("Invalid class or status selection.", "danger")
        return _redirect_with_filters()

    target_class_id = int(raw_class_id)

    try:
        with engine.begin() as conn:
            booking = conn.execute(
                text("SELECT * FROM bookings WHERE id = :booking_id FOR UPDATE"),
                {"booking_id": booking_id},
            ).mappings().first()
            if not booking:
                flash("Booking not found.", "danger")
                return _redirect_with_filters()

            if new_status in ACTIVE_SEAT_STATUSES:
                cls = conn.execute(
                    text("""
                        SELECT id, title, capacity, is_active
                        FROM classes
                        WHERE id = :target_class_id
                        FOR UPDATE
                    """),
                    {"target_class_id": target_class_id},
                ).mappings().first()
                if not cls:
                    flash("Selected class does not exist.", "danger")
                    return _redirect_with_filters()

                if not cls["is_active"]:
                    flash("Cannot keep or restore a booking for an inactive class.", "warning")
                    return _redirect_with_filters()

                duplicate = conn.execute(
                    text("""
                        SELECT id
                        FROM bookings
                        WHERE member_id = :member_id
                          AND class_id = :target_class_id
                          AND status IN ('Pending', 'Confirmed', 'Attended')
                          AND id <> :booking_id
                        LIMIT 1
                    """),
                    {
                        "member_id": booking["member_id"],
                        "target_class_id": target_class_id,
                        "booking_id": booking_id,
                    },
                ).mappings().first()
                if duplicate:
                    flash(
                        f"Member already has another active booking in '{cls['title']}'.",
                        "warning",
                    )
                    return _redirect_with_filters()

                other_row = conn.execute(
                    text("""
                        SELECT COUNT(*) AS active_count
                        FROM bookings
                        WHERE class_id = :target_class_id
                          AND status IN ('Pending', 'Confirmed', 'Attended')
                          AND id <> :booking_id
                    """),
                    {"target_class_id": target_class_id, "booking_id": booking_id},
                ).mappings().first()
                other_enrolled = other_row["active_count"]
                if other_enrolled >= cls["capacity"]:
                    flash(
                        f"'{cls['title']}' is at full capacity ({other_enrolled}/{cls['capacity']}).",
                        "danger",
                    )
                    return _redirect_with_filters()

            conn.execute(
                text("""
                    UPDATE bookings
                    SET class_id = :target_class_id,
                        status = :new_status
                    WHERE id = :booking_id
                """),
                {
                    "target_class_id": target_class_id,
                    "new_status": new_status,
                    "booking_id": booking_id,
                },
            )
            flash(f"Booking #{booking_id} updated to '{new_status}'.", "success")
            return _redirect_with_filters()

    except IntegrityError:
        flash("Update blocked due to duplicate active booking constraint.", "warning")
        return _redirect_with_filters()


@bookings_bp.route("/<int:booking_id>/attend", methods=["POST"])
def mark_attended(booking_id):
    """Quick status update from Pending/Confirmed to Attended."""
    with engine.begin() as conn:
        booking = conn.execute(
            text("""
                SELECT b.id, b.status, m.fullname, c.title AS class_title
                FROM bookings b
                JOIN members m ON b.member_id = m.id
                JOIN classes c ON b.class_id = c.id
                WHERE b.id = :booking_id
            """),
            {"booking_id": booking_id},
        ).mappings().first()

        if not booking:
            flash("Booking not found.", "danger")
        elif booking["status"] == "Canceled":
            flash("Canceled bookings cannot be marked Attended. Restore status first.", "warning")
        elif booking["status"] == "Attended":
            flash(f"Booking #{booking_id} is already marked Attended.", "info")
        else:
            conn.execute(
                text("UPDATE bookings SET status = 'Attended' WHERE id = :booking_id"),
                {"booking_id": booking_id},
            )
            flash(
                f"Marked {booking['fullname']} as Attended for '{booking['class_title']}'.",
                "success",
            )

    return _redirect_with_filters()


@bookings_bp.route("/<int:booking_id>/cancel", methods=["POST"])
def cancel_booking(booking_id):
    """Soft-delete a booking by setting status='Canceled'."""
    with engine.begin() as conn:
        booking = conn.execute(
            text("""
                SELECT b.id, b.status, m.fullname, c.title AS class_title
                FROM bookings b
                JOIN members m ON b.member_id = m.id
                JOIN classes c ON b.class_id = c.id
                WHERE b.id = :booking_id
            """),
            {"booking_id": booking_id},
        ).mappings().first()

        if not booking:
            flash("Booking not found.", "danger")
        elif booking["status"] == "Canceled":
            flash(f"Booking #{booking_id} is already Canceled.", "warning")
        else:
            conn.execute(
                text("""
                    UPDATE bookings
                    SET status = 'Canceled'
                    WHERE id = :booking_id
                """),
                {"booking_id": booking_id},
            )
            flash(
                f"Booking #{booking_id} ({booking['fullname']} — {booking['class_title']}) "
                f"was soft-deleted (status set to Canceled) and the seat was released.",
                "success",
            )

    return _redirect_with_filters()