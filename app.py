import os
from flask import Flask, url_for, redirect

from routes.plans_routes import plans_bp
from routes.members_routes import members_bp
from routes.subscriptions_routes import subscriptions_bp
from routes.attendance_routes import attendance_bp
from routes.staff_routes import staff_bp
from routes.classes_routes import classes_bp
from routes.bookings_routes import bookings_bp
from routes.payments_routes import payments_bp
from routes.attendance_report_routes import attendance_report_bp
from routes.subscriptions_report_routes import subscriptions_report_bp
from routes.staff_report_routes import staff_report_bp
from routes.members_report_routes import members_report_bp

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'ccinfom-fitness-secret-key')


app.register_blueprint(plans_bp)
app.register_blueprint(members_bp)
app.register_blueprint(subscriptions_bp)
app.register_blueprint(attendance_bp)
app.register_blueprint(staff_bp)
app.register_blueprint(classes_bp)
app.register_blueprint(bookings_bp)
app.register_blueprint(payments_bp)
app.register_blueprint(attendance_report_bp)
app.register_blueprint(subscriptions_report_bp)
app.register_blueprint(staff_report_bp)
app.register_blueprint(members_report_bp)

@app.route('/')
def home():
    return redirect(url_for('members.list_members'))

if __name__ == "__main__":
    app.run(debug=True)