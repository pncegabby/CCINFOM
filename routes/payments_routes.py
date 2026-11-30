from flask import Blueprint, render_template, request, redirect, url_for
from sqlalchemy import text
from db.db_connection import engine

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

    query = text("""
        UPDATE payments 
        SET is_refunded = TRUE, 
        refunded_at = CURRENT_TIMESTAMP 
        WHERE id = :id AND is_refunded = FALSE""")

    with engine.begin() as connection:
        connection.execute(query, {'id': id})
        return redirect(url_for('payments.list_payments', filter=filter_mode))