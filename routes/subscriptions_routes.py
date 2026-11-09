from flask import Blueprint, render_template

subscriptions_bp = Blueprint('subscriptions', __name__, url_prefix='/subscriptions', template_folder='templates')

@subscriptions_bp.route('/')
def list_subscriptions():
    return render_template('subscriptions.html')