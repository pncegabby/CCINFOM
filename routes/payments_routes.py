from flask import Blueprint, render_template

payments_bp = Blueprint('payments', __name__, url_prefix='/payments', template_folder='templates')

@payments_bp.route('/')
def list_payments():
    return render_template('payments.html')