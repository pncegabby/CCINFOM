from flask import Blueprint, render_template, request, redirect, url_for, flash
from sqlalchemy import text
from db.db_connection import engine
from decimal import Decimal

payments_bp = Blueprint('payments', __name__, url_prefix='/payments', template_folder='templates')

@payments_bp.route('/')
def list_payments():
    filter_mode = request.args.get('filter', 'report')
    sort_mode = request.args.get('sort', 'created_at')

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
        LEFT JOIN membership_plans mp ON ms.plan_id = mp.id
        LEFT JOIN bookings b ON p.booking_id = b.id
        LEFT JOIN classes c ON b.class_id = c.id
    """

    if filter_mode == 'report':
        final_query = f"{base_query} WHERE p.subscription_id IS NOT NULL AND p.payment_method = 'gcash' AND p.created_at >= NOW() - INTERVAL 30 DAY"
    else:
        final_query = f"{base_query} ORDER BY p.created_at DESC"

    with engine.connect() as connection:
        res = connection.execute(text(final_query))
        payment_list = res.fetchall()

    return render_template('payments.html', payments=payment_list, filter=filter_mode, sort=sort_mode)


@payments_bp.route('/refund', methods=['POST'])
def refund_payment():
    id = request.form.get('id')
    filter_mode = request.args.get('filter', 'report')

    with engine.begin() as connection:
        payment = connection.execute(
            text("SELECT id, subscription_id, booking_id, is_refunded FROM payments WHERE id = :id"),
            {'id': id}
        ).fetchone()

        if payment and not payment.is_refunded:
            connection.execute(
                text("""
                    UPDATE payments 
                    SET is_refunded = TRUE, 
                        refunded_at = CURRENT_TIMESTAMP 
                    WHERE id = :id AND is_refunded = FALSE
                """),
                {'id': id}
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
    return redirect(url_for('payments.list_payments', filter=filter_mode))


@payments_bp.route('/create', methods=['POST'])
def create_payment():
    raw_sub = request.form.get('subscription_id')
    raw_book = request.form.get('booking_id')
    subscription_id = int(raw_sub) if raw_sub else None
    booking_id = int(raw_book) if raw_book else None
    member_id = int(request.form.get('member_id'))
    amount_raw = request.form.get('amount')
    payment_method = (request.form.get('payment_method') or 'cash').strip().lower()
    reference_no = (request.form.get('reference_no') or '').strip()

    def get_fallback_redirect():
        if subscription_id:
            return redirect(url_for('subscriptions.list_subscriptions'))
        if booking_id:
            return redirect(url_for('bookings.list_bookings'))
        return redirect(url_for('payments.list_payments'))

    # Validate amount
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
    except Exception as e:
        flash(f"An unexpected error occurred while processing payment: {str(e)}", "error")

    return get_fallback_redirect()
