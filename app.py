import os
from flask import Flask, render_template, url_for
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL')
db = SQLAlchemy(app)

# Tables
class plans(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    

    def __repr__(self):
        return '<Plan %r>' % self.id

@app.route('/')
def overview():
    return render_template('overview.html')

@app.route('/members')
def members():
    return render_template('members.html')

@app.route('/subscriptions')
def subscriptions():
    return render_template('subscriptions.html')

@app.route('/plans')
def plans():
    return render_template('plans.html')

@app.route('/attendance')
def attendance():
    return render_template('attendance.html')

@app.route('/staff')
def staff():
    return render_template('staff.html')

@app.route('/classes')
def classes():
    return render_template('classes.html')

@app.route('/bookings')
def bookings():
    return render_template('bookings.html')

@app.route('/payments')
def payments():
    return render_template('payments.html')


if __name__ == "__main__":
    app.run(debug=True)