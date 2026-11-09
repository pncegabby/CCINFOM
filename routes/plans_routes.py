from flask import Blueprint, render_template, request, redirect, url_for
from sqlalchemy import text
from db.db_connection import engine

# Create a blueprint for all other routes
plans_bp = Blueprint('plans', __name__, url_prefix='/plans', template_folder='templates')

@plans_bp.route('/')
def list_plans():
    with engine.connect() as connection:
        
        # Get the filter URL parameter, fall back on 'active'
        filter_mode = request.args.get('filter', 'active')

        if filter_mode == 'active':
            query = text('SELECT id, name, description, fee, duration_days, status, updated_at FROM membership_plans WHERE status = "Active"')
        else:
            query = text('SELECT id, name, description, fee, duration_days, status, updated_at FROM membership_plans WHERE status IN ("Active", "Inactive")')
        
        res = connection.execute(query)
        all_plans = res.fetchall()

    return render_template('plans.html', plans=all_plans, filter=filter_mode)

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
        query = text('UPDATE membership_plans SET status = "Deleted" WHERE id = :id')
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

        return redirect(url_for('plans.list_plans'))