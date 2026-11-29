from flask import Blueprint, render_template, request
from sqlalchemy import text
from db.db_connection import engine
from datetime import datetime

subscriptions_bp = Blueprint('subscriptions', __name__, url_prefix='/subscriptions', template_folder='templates')

"""
Allowed Functions:
- Adding a member’s new subscription (member_id, status, start_date, end_date)
- Update an existing subscription’s status (status)
- Deletion is done through deactivation, which is done by setting status to “Canceled”
- View Specific Records
- List/Filter Records

View with Filter:
Viewing the start and end dates of subscriptions that have been created in the past 30 days that have been paid for.

Deletion is done through soft-deletion/deactivation because:
1. Some rows of the Payments table require subscription_id to function.
2. Instead of hard deleting any plan, “soft-deleting” it by turning status to “Canceled” will make it so that no rows referencing a specific subscription will be orphaned.

Making any update should immediately update the updated_at value to whatever time it was at that moment.
"""
@subscriptions_bp.route('/')
def list_subscriptions():
    """
    List of members' names and contact details whose subscriptions are expiring within a given Month and Year, 
    including the total count of expiring subscriptions for that period.
    """
    
    """
    members (fullname)
    members (email)
    members (phone_no)
    membership_subscriptions (status)
    membership_subscriptions (start_date)
    membership_subscriptions (end_date)
    """
    date_from = request.args.get('date_from') or None
    date_to = request.args.get('date_to') or None
    filter_mode = request.args.get('filter')
    
    with engine.connect() as connection:
        if filter_mode == 'all':
            query = text(f""" 
                SELECT  m.fullname, m.email, m.phone_no, mp.name AS plan, ms.status, ms.start_date, ms.end_date
                FROM    membership_subscriptions ms
                        JOIN members m ON m.id = ms.member_id 
                        JOIN membership_plans mp ON mp.id = ms.plan_id
            """)
        elif date_from and date_to and (datetime.strptime(date_to, "%Y-%m-%d").date() >= datetime.strptime(date_from, "%Y-%m-%d").date()):
            query = text(f"""
                SELECT  m.fullname, m.email, m.phone_no, mp.name AS plan, ms.status, ms.start_date, ms.end_date
                FROM    membership_subscriptions ms
                        JOIN members m ON m.id = ms.member_id 
                        JOIN membership_plans mp ON mp.id = ms.plan_id
                WHERE   ms.status = 'Active' AND ms.start_date >= {date_from} AND ms.end_date <= {date_to}
            """)
        else:
            query = text(f"""
                SELECT  m.fullname, m.email, m.phone_no, mp.name AS plan, ms.status, ms.start_date, ms.end_date
                FROM    membership_subscriptions ms
                        JOIN members m ON m.id = ms.member_id 
                        JOIN membership_plans mp ON mp.id = ms.plan_id
                WHERE   ms.status = 'Active' AND ms.start_date >= NOW() - INTERVAL 30 DAY
            """)
        
        res = connection.execute(query)
        subscriptions = res.fetchall()
    
    return render_template('subscriptions.html', subscriptions=subscriptions)