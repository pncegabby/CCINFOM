from flask import Blueprint, render_template
from sqlalchemy import text
from db.db_connection import engine

# Create a blueprint for all other routes
plans_bp = Blueprint('plans', __name__, url_prefix='/plans', template_folder='templates')

@plans_bp.route('/')
def list_plans():
    with engine.connect() as connection:
        query = text('SELECT id, name, fee, duration_days, updated_at FROM membership_plans')
        res = connection.execute(query)
        all_plans = res.fetchall()

    return render_template('plans.html', plans=all_plans)

