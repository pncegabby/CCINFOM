from flask import Blueprint, render_template, request, redirect, url_for
from decimal import Decimal
from sqlalchemy import text
from db.db_connection import engine

# Create a blueprint for all other routes
plans_bp = Blueprint('plans', __name__, url_prefix='/plans', template_folder='templates')

order_clauses = {
    'created_at': 'created_at DESC',
    'name': 'name ASC'
}

@plans_bp.route('/')
def list_plans():
    with engine.connect() as connection:
        
        # Get the filter URL parameter, fall back on 'active'
        filter_mode = request.args.get('filter', 'report')
        sort_mode = request.args.get('sort', 'created_at')
        order_clause = order_clauses.get(sort_mode, 'created_at DESC')
        

        if filter_mode == 'report':
            query = text(f'SELECT id, name, description, fee, duration_days, status, updated_at FROM membership_plans WHERE status = "Active" AND created_at >= YEAR(NOW()) - 1 AND fee < 2000 ORDER BY {order_clause}')
        else:
            query = text(f'SELECT id, name, description, fee, duration_days, status, updated_at FROM membership_plans WHERE status IN ("Active", "Inactive") ORDER BY {order_clause}')

        res = connection.execute(query, {'order_clause': order_clause})
        all_plans = res.fetchall()

    return render_template('plans.html', plans=all_plans, filter=filter_mode, sort=sort_mode)

#POST is for submitting the data and updating the database
@plans_bp.route('/create', methods=['POST'])
def create_plan():
    name = request.form.get('name')
    description = request.form.get('description', '')
    fee = request.form.get('fee')
    duration_days = request.form.get('duration_days')

    
    with engine.begin() as connection:
        query = text('INSERT INTO membership_plans (name, description, fee, duration_days) ' \
        'VALUES (:name, :description, :fee, :duration_days)')
        connection.execute(query, {
            'name': name,
            'description': description,
            'fee': fee,
            'duration_days': duration_days
        })

    return redirect(url_for('plans.list_plans'))

@plans_bp.route('/delete', methods=['POST'])
def delete_plan():

    with engine.begin() as connection:
        id = request.form.get('id')
        query = text('UPDATE membership_plans SET status = "Archived" WHERE id = :id')
        connection.execute(query, {'id': id})

    return redirect(url_for('plans.list_plans'))

@plans_bp.route('/update', methods=['POST'])
def update_plan():

    # MySQL natively handles when no values have been changed, updated_at is not updated
    with engine.begin() as connection:

        id = request.form.get('id')
        name = request.form.get('name')
        description = request.form.get('description')
        fee = request.form.get('fee')
        duration_days = request.form.get('duration_days')
        status = request.form.get('status')
        filter = request.form.get('filter')
        

        query = text('UPDATE membership_plans ' \
        'SET name = :name, description = :description, fee = :fee, duration_days = :duration_days, status = :status' \
        ' WHERE id = :id')

        connection.execute(query, {
            'name': name,
            'description': description,
            'fee': fee,
            'duration_days': duration_days,
            'status': status,
            'id': id
        })

        return redirect(url_for('plans.list_plans', filter=filter))