from flask import Blueprint, render_template, request, redirect, url_for, flash
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from db.db_connection import engine
from db.member_sync import expire_overdue_subscriptions

members_bp = Blueprint('members', __name__, url_prefix='/members', template_folder='templates')

order_clauses = {
    'created_at': 'created_at DESC',
    'fullname': 'fullname ASC'
}

@members_bp.route('/')
def list_members():
    with engine.begin() as connection:
        expire_overdue_subscriptions(connection)
        # Default to new members in the past 30 days
        filter_mode = request.args.get('filter', 'active_30d')
        sort_mode = request.args.get('sort', 'created_at')
        order_clause = order_clauses.get(sort_mode, 'created_at DESC')

        if filter_mode == 'active_30d':
            query = text(f"""
                SELECT id, fullname, email, phone_no, member_status, created_at, updated_at 
                FROM members 
                WHERE member_status = 'Active' 
                  AND created_at >= NOW() - INTERVAL 30 DAY 
                ORDER BY {order_clause}
            """)
        else:
            query = text(f"""
                SELECT id, fullname, email, phone_no, member_status, created_at, updated_at 
                FROM members 
                ORDER BY {order_clause}
            """)

        res = connection.execute(query)
        all_members = res.fetchall()

    return render_template('members.html', members=all_members, filter=filter_mode, sort=sort_mode)

@members_bp.route('/create', methods=['POST'])
def create_member():
    """Create a new member record defaulting to Inactive until an Active subscription is added."""
    fullname = request.form.get('fullname')
    email = request.form.get('email')
    phone_no = request.form.get('phone_no')

    try:
        with engine.begin() as connection:
            query = text("""
                INSERT INTO members (fullname, email, phone_no, member_status)
                VALUES (:fullname, :email, :phone_no, 'Inactive')
            """)
            connection.execute(query, {
                'fullname': fullname,
                'email': email,
                'phone_no': phone_no
            })
    except IntegrityError:
        flash(f"A member with email '{email}' already exists. Please use a unique email.", "error")
        return redirect(url_for('members.list_members'))

    return redirect(url_for('members.list_members'))

@members_bp.route('/update', methods=['POST'])
def update_member():
    id = request.form.get('id')
    fullname = request.form.get('fullname')
    email = request.form.get('email')
    phone_no = request.form.get('phone_no')
    member_status = request.form.get('member_status')
    filter_mode = request.form.get('filter', 'active_30d')

    try:
        with engine.begin() as connection:
            query = text("""
                UPDATE members
                SET fullname = :fullname, email = :email, phone_no = :phone_no, 
                    member_status = :member_status, updated_at = NOW()
                WHERE id = :id
            """)
            connection.execute(query, {
                'fullname': fullname,
                'email': email,
                'phone_no': phone_no,
                'member_status': member_status,
                'id': id
            })
    except IntegrityError:
        flash(f"Failed to update. Email '{email}' is already in use by another member.", "error")
        return redirect(url_for('members.list_members', filter=filter_mode))

    return redirect(url_for('members.list_members', filter=filter_mode))

@members_bp.route('/delete', methods=['POST'])
def delete_member():
    id = request.form.get('id')
    filter_mode = request.form.get('filter', 'active_30d')

    with engine.begin() as connection:
        query = text("""
            UPDATE members 
            SET member_status = 'Inactive', updated_at = NOW() 
            WHERE id = :id
        """)
        connection.execute(query, {'id': id})

    return redirect(url_for('members.list_members', filter=filter_mode))




