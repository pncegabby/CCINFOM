from flask import Blueprint, render_template

classes_bp = Blueprint('classes', __name__, url_prefix='/classes', template_folder='templates')

@classes_bp.route('/')
def list_classes():
    return render_template('classes.html')