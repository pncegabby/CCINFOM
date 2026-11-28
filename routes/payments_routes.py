from flask import Blueprint, render_template, redirect, url_for
from sqlalchemy import text
from db.db_connection import engine

payments_bp = Blueprint('payments', __name__, url_prefix='/payments', template_folder='templates')

@payments_bp.route('/')
def list_payments():
    with engine.connect() as connection:
        query = text('SELECT id, member_id, subscription_id, booking_id, amount, payment_method, updated_at FROM payments')

        res = connection.execute(query)
        payment_list = res.fetchall()

    return render_template('payments.html', payments=payment_list)

@payments_bp.route('/create')
def create_payment():
    return redirect(url_for('payments.list_payments'))

@payments_bp.route('/update')
def update_payment():
    # Only changes is_refunded
    return redirect(url_for('payments.list_payments'))

@payments_bp.route('/delete')
def delete_payment():
    # Cannot delete payments with is_refunded = TRUE
    return redirect(url_for('payments.list_payments'))
