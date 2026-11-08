from flask import Blueprint, render_template

# Create a blueprint for all other routes
plans_bp = Blueprint('plans', __name__, template_folder='templates')

@plans_bp.route('/')
def list_plans():
    return render_template('plans.html')
