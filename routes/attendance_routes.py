from flask import Blueprint, render_template

attendance_bp = Blueprint('attendance', __name__, url_prefix='/attendance', template_folder='templates')

@attendance_bp.route('/')
def list_attendance():
    return render_template('attendance.html')
