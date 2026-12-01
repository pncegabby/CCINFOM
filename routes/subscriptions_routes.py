from flask import Blueprint, render_template, request, redirect, url_for, flash
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from db.db_connection import engine
from db.member_sync import expire_overdue_subscriptions, sync_member_status
from datetime import datetime, date, timedelta

subscriptions_bp = Blueprint('subscriptions', __name__, url_prefix='/subscriptions', template_folder='templates')

VALID_STATUSES = ('Active', 'Cancelled', 'Expired')


def _redirect_with_filters():
    """Redirect back to the subscriptions list preserving active filter/date params."""
    filter_mode = request.form.get('filter') or None
    date_from = request.form.get('date_from') or None
    date_to = request.form.get('date_to') or None
    return redirect(url_for('subscriptions.list_subscriptions', filter=filter_mode, date_from=date_from, date_to=date_to))


"""
Allowed Functions:
- Adding a member’s new subscription (member_id, status, start_date, end_date)
- Update an existing subscription’s status (status)
- Deletion is done through deactivation, which is done by setting status to “Cancelled”
- View Specific Records
- List/Filter Records

View with Filter:
Viewing the start and end dates of subscriptions that have been created in the past 30 days that have been paid for.

Deletion is done through soft-deletion/deactivation because:
1. Some rows of the Payments table require subscription_id to function.
2. Instead of hard deleting any plan, “soft-deleting” it by turning status to “Cancelled” will make it so that no rows referencing a specific subscription will be orphaned.

Making any update should immediately update the updated_at value to whatever time it was at that moment.
"""
@subscriptions_bp.route('/')
def list_subscriptions():
    """
    List member subscriptions with support for showing all records, filtering by start_date range,
    or defaulting to fully paid subscriptions created within the past 30 days.
    """
    date_from = request.args.get('date_from') or None
    date_to = request.args.get('date_to') or None
    filter_mode = request.args.get('filter') or None

    base_select = """
        SELECT ms.id, ms.member_id, ms.plan_detail_id,
               m.fullname, m.email, m.phone_no,
               mp.name AS plan, pd.fee AS plan_fee, ms.status, ms.start_date, ms.end_date,
               ms.created_at, ms.updated_at,
               COALESCE((
                   SELECT SUM(p.amount)
                   FROM payments p
                   WHERE p.subscription_id = ms.id AND p.is_refunded = FALSE
               ), 0) AS total_paid
        FROM membership_subscriptions ms
        JOIN members m ON m.id = ms.member_id
        JOIN plan_details pd ON pd.id = ms.plan_detail_id
        JOIN membership_plans mp ON mp.id = pd.plan_id
    """

    params = {}
    if filter_mode == 'all':
        query = text(f"{base_select} ORDER BY ms.created_at DESC")
    elif date_from or date_to:
        start_d = None
        end_d = None
        try:
            if date_from:
                start_d = datetime.strptime(date_from, "%Y-%m-%d").date()
            if date_to:
                end_d = datetime.strptime(date_to, "%Y-%m-%d").date()
        except ValueError:
            flash("Invalid date format. Please use YYYY-MM-DD.", "error")
            return redirect(url_for('subscriptions.list_subscriptions'))

        if start_d and end_d and end_d < start_d:
            flash("'Date To' must be on or after 'Date From'.", "error")
            return redirect(url_for('subscriptions.list_subscriptions'))

        conditions = []
        if date_from:
            conditions.append("ms.start_date >= :date_from")
            params['date_from'] = date_from
        if date_to:
            conditions.append("ms.start_date <= :date_to")
            params['date_to'] = date_to

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        query = text(f"{base_select} {where_clause} ORDER BY ms.created_at DESC")
    else:
        query = text(f"""
            {base_select}
            WHERE ms.created_at >= NOW() - INTERVAL 30 DAY
              AND COALESCE((
                  SELECT SUM(p.amount)
                  FROM payments p
                  WHERE p.subscription_id = ms.id AND p.is_refunded = FALSE
              ), 0) >= pd.fee
            ORDER BY ms.created_at DESC
        """)

    with engine.begin() as connection:
        # Automatically mark past-due active subscriptions as Expired and sync member statuses
        expire_overdue_subscriptions(connection)

        subscriptions = connection.execute(query, params).fetchall()
        members = connection.execute(text("""
            SELECT id, fullname, email, member_status
            FROM members
            ORDER BY fullname ASC
        """)).fetchall()
        plans = connection.execute(text("""
            SELECT pd.id AS plan_detail_id, mp.name, pd.duration_days, pd.fee
            FROM membership_plans mp
            JOIN plan_details pd ON pd.plan_id = mp.id AND pd.status = 'Active'
            WHERE mp.is_active = 1
            ORDER BY mp.name ASC
        """)).fetchall()

    return render_template(
        'subscriptions.html',
        subscriptions=subscriptions,
        members=members,
        plans=plans,
        date_from=date_from,
        date_to=date_to,
        filter=filter_mode,
        today=date.today().isoformat()
    )


@subscriptions_bp.route('/create', methods=['POST'])
def create_subscription():
    """Create a new member subscription linked to an active plan_details row."""
    member_id = request.form.get('member_id')
    plan_detail_id = request.form.get('plan_detail_id')
    status = request.form.get('status', 'Active')
    start_date_str = request.form.get('start_date') or date.today().isoformat()

    if status not in VALID_STATUSES:
        flash("Invalid subscription status.", "error")
        return _redirect_with_filters()

    try:
        start_date_val = datetime.strptime(start_date_str, "%Y-%m-%d").date()
    except ValueError:
        flash("Invalid start date.", "error")
        return _redirect_with_filters()

    try:
        with engine.begin() as connection:
            detail_row = connection.execute(
                text("""
                    SELECT pd.duration_days
                    FROM plan_details pd
                    JOIN membership_plans mp ON mp.id = pd.plan_id
                    WHERE pd.id = :plan_detail_id AND pd.status = 'Active' AND mp.is_active = 1
                """),
                {'plan_detail_id': plan_detail_id}
            ).fetchone()

            if not detail_row:
                flash("Selected membership plan was not found or is inactive.", "error")
                return _redirect_with_filters()

            end_date_val = start_date_val + timedelta(days=detail_row.duration_days)

            # If start_date + duration is already in the past, it cannot be Active
            if status == 'Active' and end_date_val < date.today():
                status = 'Expired'

            # Prevent duplicate active subscriptions for the same member
            if status == 'Active':
                existing_active = connection.execute(text("""
                    SELECT id FROM membership_subscriptions
                    WHERE member_id = :member_id
                      AND status = 'Active'
                      AND end_date >= CURDATE()
                    LIMIT 1
                """), {'member_id': member_id}).fetchone()

                if existing_active:
                    flash("This member already has an active subscription.", "error")
                    return _redirect_with_filters()

            connection.execute(text("""
                INSERT INTO membership_subscriptions (member_id, plan_detail_id, status, start_date, end_date)
                VALUES (:member_id, :plan_detail_id, :status, :start_date, :end_date)
            """), {
                'member_id': member_id,
                'plan_detail_id': plan_detail_id,
                'status': status,
                'start_date': start_date_val,
                'end_date': end_date_val
            })

            # Sync member_status after creating subscription
            sync_member_status(connection, member_id)
    except IntegrityError:
        flash("Could not create subscription. Please verify the selected member and plan.", "error")
        return _redirect_with_filters()

    return _redirect_with_filters()


@subscriptions_bp.route('/update', methods=['POST'])
def update_subscription():
    """
    Update an existing subscription's status and/or start_date while enforcing:
    - Valid status ('Active', 'Cancelled', 'Expired') and valid YYYY-MM-DD start_date
    - Auto-recomputed end_date = start_date + plan_details.duration_days
    - Cannot set status to 'Active' if end_date < today
    - Cannot set status to 'Active' if the member already has another Active subscription
    - Cannot reactivate a subscription that has a refunded payment
    - Synchronizes members.member_status via sync_member_status()
    """
    raw_id = (request.form.get('id') or '').strip()
    new_status = (request.form.get('status') or '').strip()
    start_date_str = (request.form.get('start_date') or '').strip()

    if not raw_id.isdigit():
        flash("Invalid subscription identifier.", "error")
        return _redirect_with_filters()

    if new_status not in VALID_STATUSES:
        flash("Invalid subscription status.", "error")
        return _redirect_with_filters()

    try:
        start_date_val = datetime.strptime(start_date_str, "%Y-%m-%d").date()
    except ValueError:
        flash("Invalid start date.", "error")
        return _redirect_with_filters()

    sub_id = int(raw_id)

    try:
        with engine.begin() as connection:
            sub_row = connection.execute(
                text("""
                    SELECT ms.id, ms.member_id, ms.status, pd.duration_days
                    FROM membership_subscriptions ms
                    JOIN plan_details pd ON pd.id = ms.plan_detail_id
                    WHERE ms.id = :id
                """),
                {'id': sub_id}
            ).fetchone()

            if not sub_row:
                flash("Subscription record not found.", "error")
                return _redirect_with_filters()

            end_date_val = start_date_val + timedelta(days=sub_row.duration_days)

            if new_status == 'Active':
                if end_date_val < date.today():
                    flash(
                        "Cannot set subscription to Active because its end date is in the past.",
                        "error"
                    )
                    return _redirect_with_filters()

                has_refund = connection.execute(
                    text("""
                        SELECT 1
                        FROM payments
                        WHERE subscription_id = :id AND is_refunded = TRUE
                        LIMIT 1
                    """),
                    {'id': sub_id}
                ).fetchone()
                if has_refund:
                    flash(
                        "Cannot reactivate a subscription that has a refunded payment.",
                        "error"
                    )
                    return _redirect_with_filters()

                existing_active = connection.execute(
                    text("""
                        SELECT id
                        FROM membership_subscriptions
                        WHERE member_id = :member_id
                          AND id <> :id
                          AND status = 'Active'
                          AND end_date >= CURDATE()
                        LIMIT 1
                    """),
                    {'member_id': sub_row.member_id, 'id': sub_id}
                ).fetchone()
                if existing_active:
                    flash("This member already has another active subscription.", "error")
                    return _redirect_with_filters()

            connection.execute(
                text("""
                    UPDATE membership_subscriptions
                    SET status = :status,
                        start_date = :start_date,
                        end_date = :end_date,
                        updated_at = NOW()
                    WHERE id = :id
                """),
                {
                    'status': new_status,
                    'start_date': start_date_val,
                    'end_date': end_date_val,
                    'id': sub_id
                }
            )

            sync_member_status(connection, sub_row.member_id)
            flash("Subscription updated successfully.", "success")
    except IntegrityError:
        flash("Could not update subscription due to a database constraint.", "error")

    return _redirect_with_filters()


@subscriptions_bp.route('/delete', methods=['POST'])
def delete_subscription():
    sub_id = request.form.get('id')

    with engine.begin() as connection:
        sub_row = connection.execute(
            text("SELECT member_id FROM membership_subscriptions WHERE id = :id"),
            {'id': sub_id}
        ).fetchone()
        if sub_row:
            connection.execute(text("""
                UPDATE membership_subscriptions
                SET status = 'Cancelled', updated_at = NOW()
                WHERE id = :id
            """), {'id': sub_id})
            sync_member_status(connection, sub_row.member_id)

    return _redirect_with_filters()
