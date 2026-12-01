from flask import Blueprint, render_template, request, redirect, url_for, flash
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from db.db_connection import engine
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
    List of members' names and contact details whose subscriptions are expiring within a given Month and Year,
    including the total count of expiring subscriptions for that period.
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

        conditions = ["ms.status = 'Active'"]
        if date_from:
            conditions.append("ms.start_date >= :date_from")
            params['date_from'] = date_from
        if date_to:
            conditions.append("ms.start_date <= :date_to")
            params['date_to'] = date_to

        where_clause = " AND ".join(conditions)
        query = text(f"{base_select} WHERE {where_clause} ORDER BY ms.created_at DESC")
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
        # Automatically mark past-due active subscriptions as Expired
        connection.execute(text("""
            UPDATE membership_subscriptions
            SET status = 'Expired', updated_at = NOW()
            WHERE status = 'Active' AND end_date < CURDATE()
        """))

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
            WHERE mp.status = 'Active'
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
        return redirect(url_for('subscriptions.list_subscriptions'))

    try:
        start_date_val = datetime.strptime(start_date_str, "%Y-%m-%d").date()
    except ValueError:
        flash("Invalid start date.", "error")
        return redirect(url_for('subscriptions.list_subscriptions'))

    try:
        with engine.begin() as connection:
            detail_row = connection.execute(
                text("""
                    SELECT pd.duration_days
                    FROM plan_details pd
                    JOIN membership_plans mp ON mp.id = pd.plan_id
                    WHERE pd.id = :plan_detail_id AND pd.status = 'Active' AND mp.status = 'Active'
                """),
                {'plan_detail_id': plan_detail_id}
            ).fetchone()

            if not detail_row:
                flash("Selected membership plan was not found or is inactive.", "error")
                return redirect(url_for('subscriptions.list_subscriptions'))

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
                    return redirect(url_for('subscriptions.list_subscriptions'))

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

            # Activate inactive members when they receive an Active subscription
            if status == 'Active':
                connection.execute(text("""
                    UPDATE members
                    SET member_status = 'Active', updated_at = NOW()
                    WHERE id = :member_id AND member_status = 'Inactive'
                """), {'member_id': member_id})
    except IntegrityError:
        flash("Could not create subscription. Please verify the selected member and plan.", "error")
        return redirect(url_for('subscriptions.list_subscriptions'))

    return redirect(url_for('subscriptions.list_subscriptions'))


@subscriptions_bp.route('/update', methods=['POST'])
def update_subscription():
    sub_id = request.form.get('id')
    status = request.form.get('status')

    if status not in VALID_STATUSES:
        flash("Invalid subscription status.", "error")
        return _redirect_with_filters()

    with engine.begin() as connection:
        connection.execute(text("""
            UPDATE membership_subscriptions
            SET status = :status, updated_at = NOW()
            WHERE id = :id
        """), {'status': status, 'id': sub_id})

    return _redirect_with_filters()


@subscriptions_bp.route('/delete', methods=['POST'])
def delete_subscription():
    sub_id = request.form.get('id')

    with engine.begin() as connection:
        connection.execute(text("""
            UPDATE membership_subscriptions
            SET status = 'Cancelled', updated_at = NOW()
            WHERE id = :id
        """), {'id': sub_id})

    return _redirect_with_filters()
