from decimal import Decimal, InvalidOperation
from flask import Blueprint, render_template, request, redirect, url_for, flash
from sqlalchemy import text
from db.db_connection import engine

# Create a blueprint for membership plans
plans_bp = Blueprint('plans', __name__, url_prefix='/plans', template_folder='templates')

order_clauses = {
    'created_at': 'mp.created_at DESC',
    'name': 'mp.name ASC'
}


def _redirect_with_filters(default_filter='report'):
    """Redirect back to the plans list preserving active filter and sort parameters."""
    filter_mode = request.form.get('filter') or default_filter
    sort_mode = request.form.get('sort') or 'created_at'
    return redirect(url_for('plans.list_plans', filter=filter_mode, sort=sort_mode))


def _parse_plan_form():
    """Validate and parse plan form fields; returns (data_dict, error_message)."""
    name = (request.form.get('name') or '').strip()
    description = (request.form.get('description') or '').strip() or None
    fee_raw = (request.form.get('fee') or '').strip()
    duration_raw = (request.form.get('duration_days') or '').strip()

    if not name:
        return None, 'Plan title is required.'
    if len(name) > 150:
        return None, 'Plan title must be 150 characters or fewer.'
    if description and len(description) > 500:
        return None, 'Description must be 500 characters or fewer.'

    try:
        fee = Decimal(fee_raw)
    except (InvalidOperation, TypeError):
        return None, 'Please enter a valid numeric fee.'
    if not fee.is_finite() or fee < 0 or fee > Decimal('99999999.99'):
        return None, 'Fee must be between PHP 0.00 and PHP 99,999,999.99.'

    try:
        duration_days = int(duration_raw)
    except (ValueError, TypeError):
        return None, 'Duration must be a whole number of days.'
    if duration_days <= 0:
        return None, 'Duration must be greater than 0 days.'

    return {
        'name': name,
        'description': description,
        'fee': fee,
        'duration_days': duration_days,
    }, None


@plans_bp.route('/')
def list_plans():
    """List membership plans joined with their active (or latest) detail version."""
    filter_mode = request.args.get('filter', 'report')
    sort_mode = request.args.get('sort', 'created_at')
    order_clause = order_clauses.get(sort_mode, 'mp.created_at DESC')

    if filter_mode == 'report':
        query = text(f"""
            SELECT mp.id, mp.name, mp.description, pd.fee, pd.duration_days,
                   mp.is_active, mp.created_at, mp.updated_at, pd.id AS detail_id
            FROM membership_plans mp
            JOIN plan_details pd
              ON pd.plan_id = mp.id AND pd.status = 'Active'
            WHERE mp.is_active = TRUE
              AND mp.created_at >= NOW() - INTERVAL 1 YEAR
              AND pd.fee < 2000
            ORDER BY {order_clause}
        """)
    else:
        query = text(f"""
            SELECT mp.id, mp.name, mp.description, pd.fee, pd.duration_days,
                   mp.is_active, mp.created_at, mp.updated_at, pd.id AS detail_id
            FROM membership_plans mp
            JOIN plan_details pd
              ON pd.plan_id = mp.id AND pd.status = 'Active'
            ORDER BY {order_clause}
        """)

    with engine.connect() as connection:
        res = connection.execute(query)
        all_plans = res.fetchall()

    return render_template('plans.html', plans=all_plans, filter=filter_mode, sort=sort_mode)


@plans_bp.route('/create', methods=['POST'])
def create_plan():
    """Create a new membership plan and its initial active plan_details row."""
    data, error = _parse_plan_form()
    if error:
        flash(error, 'error')
        return _redirect_with_filters()

    with engine.begin() as connection:
        res = connection.execute(
            text('INSERT INTO membership_plans (name, description) VALUES (:name, :description)'),
            {'name': data['name'], 'description': data['description']}
        )
        plan_id = res.lastrowid
        connection.execute(
            text("""
                INSERT INTO plan_details (plan_id, fee, duration_days, status)
                VALUES (:plan_id, :fee, :duration_days, 'Active')
            """),
            {'plan_id': plan_id, 'fee': data['fee'], 'duration_days': data['duration_days']}
        )

    flash('Membership plan created successfully.', 'success')
    return _redirect_with_filters()


@plans_bp.route('/delete', methods=['POST'])
def delete_plan():
    """Soft-delete (deactivate) a membership plan while keeping its current plan_details row Active."""
    plan_id = request.form.get('id')
    with engine.begin() as connection:
        connection.execute(
            text("UPDATE membership_plans SET is_active = 0, updated_at = NOW() WHERE id = :id"),
            {'id': plan_id}
        )

    flash('Membership plan deactivated.', 'success')
    return _redirect_with_filters()


@plans_bp.route('/reactivate', methods=['POST'])
def reactivate_plan():
    """Reactivate an inactive membership plan by setting is_active back to 1."""
    plan_id = request.form.get('id')
    with engine.begin() as connection:
        connection.execute(
            text("UPDATE membership_plans SET is_active = 1, updated_at = NOW() WHERE id = :id"),
            {'id': plan_id}
        )

    flash('Membership plan reactivated.', 'success')
    return _redirect_with_filters(default_filter='all')


@plans_bp.route('/update', methods=['POST'])
def update_plan():
    """Update plan metadata in place, and create a new plan_details version if fee or duration changed."""
    plan_id = request.form.get('id')

    data, error = _parse_plan_form()
    if error:
        flash(error, 'error')
        return _redirect_with_filters()

    name = data['name']
    description = data['description']
    new_fee = data['fee']
    new_duration = data['duration_days']

    with engine.begin() as connection:
        current_detail = connection.execute(
            text("""
                SELECT id, fee, duration_days
                FROM plan_details
                WHERE plan_id = :plan_id AND status = 'Active'
                LIMIT 1
            """),
            {'plan_id': plan_id}
        ).fetchone()

        connection.execute(
            text("""
                UPDATE membership_plans
                SET name = :name, description = :description
                WHERE id = :id
            """),
            {'name': name, 'description': description, 'id': plan_id}
        )

        detail_changed = (
            current_detail is None
            or current_detail.fee != new_fee
            or current_detail.duration_days != new_duration
        )

        if detail_changed:
            if current_detail is not None:
                connection.execute(
                    text("UPDATE plan_details SET status = 'Inactive' WHERE id = :detail_id"),
                    {'detail_id': current_detail.id}
                )
            connection.execute(
                text("""
                    INSERT INTO plan_details (plan_id, fee, duration_days, status)
                    VALUES (:plan_id, :fee, :duration_days, 'Active')
                """),
                {'plan_id': plan_id, 'fee': new_fee, 'duration_days': new_duration}
            )
            # Touch updated_at on the parent plan when a new detail version is created
            connection.execute(
                text("UPDATE membership_plans SET updated_at = NOW() WHERE id = :id"),
                {'id': plan_id}
            )

    flash('Membership plan updated successfully.', 'success')
    return _redirect_with_filters()
