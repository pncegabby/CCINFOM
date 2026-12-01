
from decimal import Decimal, InvalidOperation

from flask import (
    Blueprint, current_app, flash,
    redirect, render_template, request, url_for
)
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from db.db_connection import engine

staff_bp = Blueprint(
    'staff',
    __name__,
    url_prefix='/staff',
    template_folder='templates'
)


# Validate information for creating and editing staff
def validate_staff_form():
    fullname = request.form.get('fullname', '').strip()
    role = request.form.get('role', '').strip()
    email = request.form.get('email', '').strip()
    phone_no = request.form.get('phone_no', '').strip()
    salary_input = request.form.get('monthly_salary', '').strip()

    if not all([fullname, role, email, phone_no, salary_input]):
        return None, 'Please complete every field.'

    if role not in ('Trainer', 'Receptionist', 'Manager'):
        return None, 'Please select a valid staff role.'

    if (len(fullname) > 100 or len(role) > 50 or
            len(email) > 255 or len(phone_no) > 20):
        return None, 'One or more fields exceed the allowed length.'

    if (email.count('@') != 1 or ' ' in email or
            not all(email.split('@')) or
            '.' not in email.split('@')[1]):
        return None, 'Please enter a valid email address.'

    try:
        salary = Decimal(salary_input)
    except InvalidOperation:
        return None, 'Monthly salary must be a number.'

    if (not salary.is_finite() or salary < 0 or
            salary > Decimal('99999999.99') or
            salary != salary.quantize(Decimal('0.01'))):
        return None, (
            'Enter a nonnegative salary with at most two decimal places.'
        )

    return {
        'fullname': fullname,
        'role': role,
        'email': email,
        'phone_no': phone_no,
        'monthly_salary': salary
    }, None


# VIEW ALL STAFF / FILTER RECENT TRAINERS
@staff_bp.route('/')
def list_staff():
    filter_mode = request.args.get('filter', 'all')

    if filter_mode == 'trainers':
        query = text("""
            SELECT *
            FROM staff
            WHERE role = 'Trainer'
              AND monthly_salary > 10000
              AND created_at >= NOW() - INTERVAL 30 DAY
            ORDER BY created_at DESC, id DESC
        """)
    else:
        filter_mode = 'all'
        query = text("""
            SELECT *
            FROM staff
            ORDER BY created_at DESC, id DESC
        """)

    with engine.connect() as connection:
        staff_records = connection.execute(
            query
        ).mappings().all()

    return render_template(
        'staff.html',
        staff_records=staff_records,
        filter_mode=filter_mode
    )


# ADD NEW STAFF
@staff_bp.route('/create', methods=['POST'])
def create_staff():
    values, error = validate_staff_form()

    if error:
        flash(error, 'error')
        return redirect(url_for('staff.list_staff'))

    try:
        with engine.begin() as connection:
            connection.execute(text("""
                INSERT INTO staff
                    (fullname, role, email, phone_no, monthly_salary)
                VALUES
                    (:fullname, :role, :email, :phone_no, :monthly_salary)
            """), values)

    except IntegrityError:
        flash(f"A staff member with email '{values['email']}' already exists. Please use a unique email.", 'error')
        return redirect(url_for('staff.list_staff'))
    except SQLAlchemyError:
        current_app.logger.exception('Could not create staff member')
        flash('Database error: staff member was not saved.', 'error')
        return redirect(url_for('staff.list_staff'))

    flash('Staff member added successfully.', 'success')
    return redirect(url_for('staff.list_staff'))


# EDIT EXISTING STAFF
@staff_bp.route('/<int:staff_id>/update', methods=['POST'])
def update_staff(staff_id):
    filter_mode = request.form.get('filter', 'all')

    if filter_mode not in ('all', 'trainers'):
        filter_mode = 'all'

    values, error = validate_staff_form()

    if error:
        flash(error, 'error')
        return redirect(url_for(
            'staff.list_staff', filter=filter_mode
        ))

    values['id'] = staff_id

    try:
        with engine.begin() as connection:
            found = connection.execute(
                text("SELECT id FROM staff WHERE id = :id"),
                {'id': staff_id}
            ).first() is not None

            if found:
                connection.execute(text("""
                    UPDATE staff
                    SET fullname = :fullname,
                        role = :role,
                        email = :email,
                        phone_no = :phone_no,
                        monthly_salary = :monthly_salary,
                        updated_at = NOW()
                    WHERE id = :id
                """), values)

    except IntegrityError:
        flash(f"Failed to update. Email '{values['email']}' is already in use by another staff member.", 'error')
        return redirect(url_for(
            'staff.list_staff', filter=filter_mode
        ))
    except SQLAlchemyError:
        current_app.logger.exception('Could not update staff member')
        flash('Database error: staff changes were not saved.', 'error')
        return redirect(url_for(
            'staff.list_staff', filter=filter_mode
        ))

    if not found:
        flash('Staff record not found.', 'error')
    else:
        flash('Staff member updated successfully.', 'success')

    return redirect(url_for(
        'staff.list_staff', filter=filter_mode
    ))

# DEACTIVATE STAFF (SOFT DELETE)
@staff_bp.route('/<int:staff_id>/deactivate', methods=['POST'])
def deactivate_staff(staff_id):
    filter_mode = request.form.get('filter', 'all')

    if filter_mode not in ('all', 'trainers'):
        filter_mode = 'all'

    try:
        with engine.begin() as connection:
            result = connection.execute(text("""
                UPDATE staff
                SET is_active = 0,
                    updated_at = NOW()
                WHERE id = :id
                  AND is_active = 1
            """), {
                'id': staff_id
            })

            changed = result.rowcount

    except SQLAlchemyError:
        current_app.logger.exception(
            'Could not deactivate staff member'
        )
        flash('Database error: staff was not deactivated.', 'error')
        return redirect(url_for(
            'staff.list_staff', filter=filter_mode
        ))

    if changed == 0:
        flash('Staff not found or already inactive.', 'error')
    else:
        flash('Staff member deactivated successfully.', 'success')

    return redirect(url_for(
        'staff.list_staff', filter=filter_mode
    ))
