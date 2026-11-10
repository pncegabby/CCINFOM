from flask import Blueprint, render_template, request, redirect, url_for
from sqlalchemy import text
from db.db_connection import engine

members_bp = Blueprint('members', __name__, url_prefix='/members', template_folder='templates')

order_clauses = {
    'created_at': 'created_at DESC',
    'fullname': 'fullname ASC'
}

@members_bp.route('/')
def list_members():
    with engine.connect() as connection:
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