from decimal import Decimal
from flask import Blueprint, render_template, request, redirect, url_for, flash
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from db.db_connection import engine

payments_bp = Blueprint('payments', __name__, url_prefix='/payments', template_folder='templates')

ORDER_CLAUSES = {
    'created_at': 'p.created_at DESC',
    'amount': 'p.amount DESC',
    'member_name': 'm.fullname ASC'
}
VALID_METHODS = ('cash', 'gcash')


@payments_bp.route('/')
def list_payments():
    filter_mode = request.args.get('filter', 'report')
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

    if filter_mode == 'report':
        final_query = (
            f"{base_query} WHERE p.subscription_id IS NOT NULL AND p.payment_method = 'gcash' AND p.created_at >= NOW() - INTERVAL 30 DAY ORDER BY {order_clause}"
        )
    else:
        final_query = f"{base_query} ORDER BY {order_clause}"

    with engine.connect() as connection:
        res = connection.execute(text(final_query))
        payment_list = res.fetchall()

    return render_template('payments.html', payments=payment_list, filter=filter_mode, sort=sort_mode)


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

            # Auto-cancel subscription if refunded
            if payment.subscription_id:
                connection.execute(
                    text("""
                        UPDATE membership_subscriptions
                        SET status = 'Cancelled',
                            updated_at = CURRENT_TIMESTAMP
                        WHERE id = :sub_id AND status = 'Active'
                    """),
                    {'sub_id': payment.subscription_id}
                )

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

    return redirect(url_for('payments.list_payments', filter=filter_mode, sort=sort_mode))


@payments_bp.route('/delete', methods=['POST'])
def delete_payment():
    """Hard-delete a mistaken payment record unless it has already been refunded."""
    payment_id = request.form.get('id')
    filter_mode = request.form.get('filter') or request.args.get('filter', 'report')
    sort_mode = request.form.get('sort') or request.args.get('sort', 'created_at')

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

    return redirect(url_for('payments.list_payments', filter=filter_mode, sort=sort_mode))


@payments_bp.route('/create', methods=['POST'])
def create_payment():
    """Record a new (full or partial) payment for a subscription or class booking."""
    raw_sub = request.form.get('subscription_id')
    raw_book = request.form.get('booking_id')
    subscription_id = int(raw_sub) if raw_sub else None
    booking_id = int(raw_book) if raw_book else None
    member_id = int(request.form.get('member_id'))
    amount_raw = request.form.get('amount')
    payment_method = (request.form.get('payment_method') or 'cash').strip().lower()
    raw_reference_no = (request.form.get('reference_no') or '').strip()

    def get_fallback_redirect():
        """Return to the originating subscriptions, bookings, or payments page."""
        if subscription_id:
            return redirect(url_for('subscriptions.list_subscriptions'))
        if booking_id:
            return redirect(url_for('bookings.list_bookings'))
        return redirect(url_for('payments.list_payments'))

    if payment_method == 'cash':
        reference_no = None
    else:
        if not raw_reference_no:
            flash("Reference number is required for GCash payments.", "error")
            return get_fallback_redirect()
        reference_no = raw_reference_no

    # Validate amount (partial payments allowed as long as > 0)
    try:
        amount = Decimal(amount_raw)
        if amount <= Decimal('0'):
            flash("Payment amount must be greater than PHP 0.00.", "error")
            return get_fallback_redirect()
    except Exception as e:
        flash(f"Please enter a valid numeric payment amount: {e}", "error")
        return get_fallback_redirect()

    try:
        with engine.begin() as connection:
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

    return get_fallback_redirect()
