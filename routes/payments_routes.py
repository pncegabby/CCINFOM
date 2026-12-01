from datetime import datetime
from decimal import Decimal
from flask import Blueprint, render_template, request, redirect, url_for, flash
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from db.db_connection import engine
from db.member_sync import sync_member_status

payments_bp = Blueprint('payments', __name__, url_prefix='/payments', template_folder='templates')

ORDER_CLAUSES = {
    'created_at': 'p.created_at DESC',
    'amount': 'p.amount DESC',
    'member_name': 'm.fullname ASC'
}
VALID_METHODS = ('cash', 'gcash')


def _redirect_with_filters(source=None):
    """Redirect back to the payments list preserving active filter and sort parameters."""
    params = source if source is not None else request.form
    return redirect(url_for(
        'payments.list_payments',
        filter=params.get('filter') or 'report',
        sort=params.get('sort') or 'created_at',
        member_id=params.get('member_id') or None,
        payment_method=params.get('payment_method') or None,
        is_refunded=params.get('is_refunded') or None,
        date_from=params.get('date_from') or None,
        date_to=params.get('date_to') or None,
    ))


@payments_bp.route('/')
def list_payments():
    """List payments with report preset or filters by member, method, refund status, and date range."""
    raw_member_id = (request.args.get('member_id') or '').strip()
    payment_method = (request.args.get('payment_method') or '').strip().lower()
    is_refunded = (request.args.get('is_refunded') or '').strip()
    date_from = (request.args.get('date_from') or '').strip()
    date_to = (request.args.get('date_to') or '').strip()

    has_custom_filters = any([raw_member_id, payment_method, is_refunded, date_from, date_to])
    filter_mode = 'all' if has_custom_filters else request.args.get('filter', 'report')
    sort_mode = request.args.get('sort', 'created_at')
    order_clause = ORDER_CLAUSES.get(sort_mode, 'p.created_at DESC')

    base_query = """
        SELECT 
            p.id,
            p.reference_no,
            p.amount,
            p.payment_method,
            p.is_refunded,
            p.refunded_at,
            p.created_at,
            m.fullname AS member_name,
            COALESCE(mp.name, c.title) AS item_name,
            IF(p.subscription_id IS NOT NULL, 'Subscription', 'Class Booking') AS item_type
        FROM payments p
        JOIN members m ON p.member_id = m.id
        LEFT JOIN membership_subscriptions ms ON p.subscription_id = ms.id
        LEFT JOIN plan_details pd ON ms.plan_detail_id = pd.id
        LEFT JOIN membership_plans mp ON pd.plan_id = mp.id
        LEFT JOIN bookings b ON p.booking_id = b.id
        LEFT JOIN classes c ON b.class_id = c.id
    """

    params = {}
    if filter_mode == 'report':
        final_query = (
            f"{base_query} WHERE p.subscription_id IS NOT NULL AND p.payment_method = 'gcash' AND p.created_at >= NOW() - INTERVAL 30 DAY ORDER BY {order_clause}"
        )
    else:
        conditions = []
        if raw_member_id.isdigit():
            conditions.append("p.member_id = :member_id")
            params['member_id'] = int(raw_member_id)

        if payment_method in VALID_METHODS:
            conditions.append("p.payment_method = :payment_method")
            params['payment_method'] = payment_method

        if is_refunded in ('0', '1'):
            conditions.append("p.is_refunded = :is_refunded")
            params['is_refunded'] = (is_refunded == '1')

        start_d = None
        end_d = None
        try:
            if date_from:
                start_d = datetime.strptime(date_from, "%Y-%m-%d").date()
            if date_to:
                end_d = datetime.strptime(date_to, "%Y-%m-%d").date()
        except ValueError:
            flash("Invalid date format. Please use YYYY-MM-DD.", "error")
            return redirect(url_for('payments.list_payments', filter='all', sort=sort_mode))

        if start_d and end_d and end_d < start_d:
            flash("'Date To' must be on or after 'Date From'.", "error")
            return redirect(url_for('payments.list_payments', filter='all', sort=sort_mode))

        if date_from:
            conditions.append("DATE(p.created_at) >= :date_from")
            params['date_from'] = date_from
        if date_to:
            conditions.append("DATE(p.created_at) <= :date_to")
            params['date_to'] = date_to

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        final_query = f"{base_query} {where_clause} ORDER BY {order_clause}"

    with engine.connect() as connection:
        payment_list = connection.execute(text(final_query), params).fetchall()
        members = connection.execute(
            text("SELECT id, fullname FROM members ORDER BY fullname ASC")
        ).fetchall()

    return render_template(
        'payments.html',
        payments=payment_list,
        members=members,
        filter=filter_mode,
        sort=sort_mode,
        filters={
            'member_id': raw_member_id,
            'payment_method': payment_method,
            'is_refunded': is_refunded,
            'date_from': date_from,
            'date_to': date_to,
        },
    )


@payments_bp.route('/refund', methods=['POST'])
def refund_payment():
    """Mark a payment as refunded and cancel its associated subscription or booking."""
    payment_id = request.form.get('id')
    filter_mode = request.form.get('filter', 'report')
    sort_mode = request.form.get('sort', 'created_at')

    with engine.begin() as connection:
        payment = connection.execute(
            text("SELECT id, subscription_id, booking_id, is_refunded FROM payments WHERE id = :id"),
            {'id': payment_id}
        ).fetchone()

        if not payment:
            flash("Payment record not found.", "error")
        elif payment.is_refunded:
            flash("This payment has already been refunded.", "warning")
        else:
            connection.execute(
                text("""
                    UPDATE payments 
                    SET is_refunded = TRUE, 
                        refunded_at = CURRENT_TIMESTAMP 
                    WHERE id = :id AND is_refunded = FALSE
                """),
                {'id': payment_id}
            )

            # Auto-cancel subscription if refunded and sync member_status
            if payment.subscription_id:
                sub_row = connection.execute(
                    text("SELECT member_id FROM membership_subscriptions WHERE id = :sub_id"),
                    {'sub_id': payment.subscription_id}
                ).fetchone()
                connection.execute(
                    text("""
                        UPDATE membership_subscriptions
                        SET status = 'Cancelled',
                            updated_at = CURRENT_TIMESTAMP
                        WHERE id = :sub_id AND status = 'Active'
                    """),
                    {'sub_id': payment.subscription_id}
                )
                if sub_row:
                    sync_member_status(connection, sub_row.member_id)

            # Auto-cancel booking if refunded
            if payment.booking_id:
                connection.execute(
                    text("""
                        UPDATE bookings
                        SET status = 'Canceled',
                            updated_at = CURRENT_TIMESTAMP
                        WHERE id = :booking_id AND status != 'Canceled'
                    """),
                    {'booking_id': payment.booking_id}
                )
            flash("Payment refunded successfully.", "success")

    return _redirect_with_filters()


@payments_bp.route('/delete', methods=['POST'])
def delete_payment():
    """Hard-delete a mistaken payment record unless it has already been refunded."""
    payment_id = request.form.get('id')

    with engine.begin() as connection:
        payment = connection.execute(
            text("SELECT id, is_refunded FROM payments WHERE id = :id"),
            {'id': payment_id}
        ).fetchone()

        if not payment:
            flash("Payment record not found.", "error")
        elif payment.is_refunded:
            flash("Refunded payments cannot be deleted.", "error")
        else:
            connection.execute(
                text("DELETE FROM payments WHERE id = :id"),
                {'id': payment_id}
            )
            flash("Mistaken payment record deleted successfully.", "success")

    return _redirect_with_filters()


@payments_bp.route('/create', methods=['POST'])
def create_payment():
    """Record a new (full or partial) payment for a subscription or class booking."""
    raw_redirect = (request.form.get('redirect_url') or '').strip()
    redirect_target = (
        raw_redirect
        if raw_redirect.startswith('/') and not raw_redirect.startswith('//')
        else url_for('payments.list_payments')
    )

    raw_sub = (request.form.get('subscription_id') or '').strip()
    raw_book = (request.form.get('booking_id') or '').strip()
    raw_member = (request.form.get('member_id') or '').strip()
    amount_raw = request.form.get('amount')
    payment_method = (request.form.get('payment_method') or 'cash').strip().lower()
    raw_reference_no = (request.form.get('reference_no') or '').strip()

    try:
        member_id = int(raw_member)
        subscription_id = int(raw_sub) if raw_sub else None
        booking_id = int(raw_book) if raw_book else None
    except (ValueError, TypeError):
        flash("Invalid member, subscription, or booking identifier.", "error")
        return redirect(redirect_target)

    if (subscription_id is None) == (booking_id is None):
        flash("A payment must be linked to either a subscription or a class booking.", "error")
        return redirect(redirect_target)

    if payment_method == 'cash':
        reference_no = None
    else:
        if not raw_reference_no:
            flash("Reference number is required for GCash payments.", "error")
            return redirect(redirect_target)
        reference_no = raw_reference_no

    # Validate amount (partial payments allowed as long as > 0)
    try:
        amount = Decimal(amount_raw)
        if amount <= Decimal('0'):
            flash("Payment amount must be greater than PHP 0.00.", "error")
            return redirect(redirect_target)
    except Exception as e:
        flash(f"Please enter a valid numeric payment amount: {e}", "error")
        return redirect(redirect_target)

    try:
        with engine.begin() as connection:
            if subscription_id is not None:
                owner = connection.execute(
                    text("""
                        SELECT ms.member_id, ms.status, pd.fee
                        FROM membership_subscriptions ms
                        JOIN plan_details pd ON pd.id = ms.plan_detail_id
                        WHERE ms.id = :id
                    """),
                    {'id': subscription_id}
                ).fetchone()
                if not owner or owner.member_id != member_id:
                    flash("Selected subscription does not belong to the specified member.", "error")
                    return redirect(redirect_target)
                if owner.status == 'Cancelled':
                    flash("Cannot record payment for a cancelled subscription.", "error")
                    return redirect(redirect_target)
                total_paid = connection.execute(
                    text("""
                        SELECT COALESCE(SUM(amount), 0) AS total_paid
                        FROM payments
                        WHERE subscription_id = :id AND is_refunded = FALSE
                    """),
                    {'id': subscription_id}
                ).scalar() or Decimal('0')
                remaining = Decimal(owner.fee) - Decimal(total_paid)
                if amount > remaining:
                    flash(
                        f"Payment exceeds remaining balance (PHP {max(remaining, Decimal('0')):.2f}).",
                        "error"
                    )
                    return redirect(redirect_target)
            else:
                owner = connection.execute(
                    text("""
                        SELECT b.member_id, b.status, c.fee
                        FROM bookings b
                        JOIN classes c ON c.id = b.class_id
                        WHERE b.id = :id
                    """),
                    {'id': booking_id}
                ).fetchone()
                if not owner or owner.member_id != member_id:
                    flash("Selected booking does not belong to the specified member.", "error")
                    return redirect(redirect_target)
                if owner.status == 'Canceled':
                    flash("Cannot record payment for a canceled booking.", "error")
                    return redirect(redirect_target)
                total_paid = connection.execute(
                    text("""
                        SELECT COALESCE(SUM(amount), 0) AS total_paid
                        FROM payments
                        WHERE booking_id = :id AND is_refunded = FALSE
                    """),
                    {'id': booking_id}
                ).scalar() or Decimal('0')
                remaining = Decimal(owner.fee) - Decimal(total_paid)
                if amount > remaining:
                    flash(
                        f"Payment exceeds remaining balance (PHP {max(remaining, Decimal('0')):.2f}).",
                        "error"
                    )
                    return redirect(redirect_target)

            query = text("""
                INSERT INTO payments (member_id, subscription_id, booking_id, reference_no, amount, payment_method)
                VALUES (:member_id, :subscription_id, :booking_id, :reference_no, :amount, :payment_method)
            """)
            connection.execute(query, {
                'member_id': member_id,
                'subscription_id': subscription_id,
                'booking_id': booking_id,
                'reference_no': reference_no,
                'amount': amount,
                'payment_method': payment_method
            })
        flash("Payment recorded successfully.", "success")
    except IntegrityError:
        flash(f"Reference number '{reference_no}' is already in use or payment could not be linked.", "error")
    except Exception as e:
        flash(f"An unexpected error occurred while processing payment: {str(e)}", "error")

    return redirect(redirect_target)
