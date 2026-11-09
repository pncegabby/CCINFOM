from flask import Blueprint, render_template

staff_bp = Blueprint('staff', __name__, url_prefix='/staff', template_folder='templates')

@staff_bp.route('/')
def list_staff():
    return render_template('staff.html')