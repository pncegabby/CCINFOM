from flask import Blueprint, render_template

bookings_bp = Blueprint('bookings', __name__, url_prefix='/bookings', template_folder='templates')

@bookings_bp.route('/')
def list_bookings():
    return render_template('bookings.html')