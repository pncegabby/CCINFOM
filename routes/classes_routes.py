
from datetime import datetime
from decimal import Decimal, InvalidOperation

from flask import (
    Blueprint, current_app, flash,
    redirect, render_template, request, url_for
)
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from db.db_connection import engine

classes_bp = Blueprint(
    'classes',
    __name__,
    url_prefix='/classes'
)


# VIEW ALL CLASSES / FILTER ROOM 1B
@classes_bp.route('/')
def list_classes():
    filter_mode = request.args.get('filter', 'all')

    if filter_mode == 'room1b':
        query = text("""
            SELECT c.*, s.fullname AS trainer_name
            FROM classes c
            INNER JOIN staff s ON c.trainer_id = s.id
            WHERE c.room_number = '1B'
              AND TIMESTAMPDIFF(
                  SECOND, c.starts_at, c.ends_at
              ) > 3600
              AND c.capacity > 15
            ORDER BY c.starts_at DESC, c.id DESC
        """)
    else:
        filter_mode = 'all'
        query = text("""
            SELECT c.*, s.fullname AS trainer_name
            FROM classes c
            INNER JOIN staff s ON c.trainer_id = s.id
            ORDER BY c.starts_at DESC, c.id DESC
        """)

    with engine.connect() as connection:
        class_records = connection.execute(
            query
        ).mappings().all()

        # Only active trainers can be assigned to new classes
        trainers = connection.execute(text("""
            SELECT id, fullname
            FROM staff
            WHERE role = 'Trainer'
              AND is_active = 1
            ORDER BY fullname, id
        """)).mappings().all()

    return render_template(
        'classes.html',
        class_records=class_records,
        trainers=trainers,
        filter_mode=filter_mode
    )


# ADD NEW SCHEDULED CLASS
@classes_bp.route('/create', methods=['POST'])
def create_class():
    title = request.form.get('title', '').strip()
    trainer_input = request.form.get('trainer_id', '').strip()
    fee_input = request.form.get('fee', '').strip()
    capacity_input = request.form.get('capacity', '').strip()
    room_number = request.form.get('room_number', '').strip()
    starts_input = request.form.get('starts_at', '').strip()
    ends_input = request.form.get('ends_at', '').strip()

    # Check required fields
    if not all([
        title, trainer_input, fee_input,
        capacity_input, room_number,
        starts_input, ends_input
    ]):
        flash('Please complete every field.', 'error')
        return redirect(url_for('classes.list_classes'))

    # Check text lengths
    if len(title) > 150 or len(room_number) > 20:
        flash('Class name or room number is too long.', 'error')
        return redirect(url_for('classes.list_classes'))

    # Validate trainer ID and capacity
    try:
        trainer_id = int(trainer_input)
        capacity = int(capacity_input)
    except ValueError:
        flash('Trainer and capacity must have valid IDs/numbers.', 'error')
        return redirect(url_for('classes.list_classes'))

    if trainer_id <= 0 or capacity <= 0 or capacity > 2147483647:
        flash('Select a valid trainer and positive capacity.', 'error')
        return redirect(url_for('classes.list_classes'))

    # Validate class fee
    try:
        fee = Decimal(fee_input)
    except InvalidOperation:
        flash('Class fee must be a number.', 'error')
        return redirect(url_for('classes.list_classes'))

    if (not fee.is_finite() or fee < 0 or
            fee > Decimal('99999999.99') or
            fee != fee.quantize(Decimal('0.01'))):
        flash(
            'Enter a valid nonnegative fee with at most two decimal places.',
            'error'
        )
        return redirect(url_for('classes.list_classes'))

    # Validate class schedule
    try:
        starts_at = datetime.fromisoformat(starts_input)
        ends_at = datetime.fromisoformat(ends_input)
    except ValueError:
        flash('Please enter valid dates and times.', 'error')
        return redirect(url_for('classes.list_classes'))

    if starts_at >= ends_at:
        flash('End time must be later than start time.', 'error')
        return redirect(url_for('classes.list_classes'))

    # Save new class
    try:
        with engine.begin() as connection:

            # Check that the assigned trainer exists and is active
            trainer = connection.execute(text("""
                SELECT id
                FROM staff
                WHERE id = :trainer_id
                  AND role = 'Trainer'
                  AND is_active = 1
            """), {
                'trainer_id': trainer_id
            }).first()

            if trainer is None:
                flash(
                    'Select an existing active trainer.',
                    'error'
                )
                return redirect(url_for('classes.list_classes'))

            connection.execute(text("""
                INSERT INTO classes (
                    trainer_id,
                    title,
                    fee,
                    capacity,
                    room_number,
                    starts_at,
                    ends_at
                )
                VALUES (
                    :trainer_id,
                    :title,
                    :fee,
                    :capacity,
                    :room_number,
                    :starts_at,
                    :ends_at
                )
            """), {
                'trainer_id': trainer_id,
                'title': title,
                'fee': fee,
                'capacity': capacity,
                'room_number': room_number,
                'starts_at': starts_at,
                'ends_at': ends_at
            })

    except SQLAlchemyError:
        current_app.logger.exception('Could not create class')
        flash('Database error: class was not saved.', 'error')
        return redirect(url_for('classes.list_classes'))

    flash('Scheduled class added successfully.', 'success')
    return redirect(url_for('classes.list_classes'))

# EDIT AN EXISTING SCHEDULED CLASS
@classes_bp.route('/<int:class_id>/update', methods=['POST'])
def update_class(class_id):
    filter_mode = request.form.get('filter', 'all')

    if filter_mode not in ('all', 'room1b'):
        filter_mode = 'all'

    def return_to_list():
        return redirect(url_for(
            'classes.list_classes', filter=filter_mode
        ))

    title = request.form.get('title', '').strip()
    room_number = request.form.get('room_number', '').strip()
    capacity_input = request.form.get('capacity', '').strip()
    starts_input = request.form.get('starts_at', '').strip()
    ends_input = request.form.get('ends_at', '').strip()

    # Validate required fields
    if not all([
        title, room_number, capacity_input,
        starts_input, ends_input
    ]):
        flash('Please complete every field.', 'error')
        return return_to_list()

    if len(title) > 150 or len(room_number) > 20:
        flash('Class name or room number is too long.', 'error')
        return return_to_list()

    # Validate capacity
    try:
        capacity = int(capacity_input)
    except ValueError:
        flash('Capacity must be a whole number.', 'error')
        return return_to_list()

    if capacity <= 0 or capacity > 2147483647:
        flash('Capacity must be a positive number.', 'error')
        return return_to_list()

    # Validate start and end times
    try:
        starts_at = datetime.fromisoformat(starts_input)
        ends_at = datetime.fromisoformat(ends_input)
    except ValueError:
        flash('Please enter valid dates and times.', 'error')
        return return_to_list()

    if ends_at <= starts_at:
        flash('End time must be later than start time.', 'error')
        return return_to_list()

    # Update the existing class
    try:
        with engine.begin() as connection:
            existing = connection.execute(text("""
                SELECT id
                FROM classes
                WHERE id = :id
            """), {'id': class_id}).first()

            if existing is None:
                flash('Scheduled class not found.', 'error')
                return return_to_list()

            enrolled_row = connection.execute(text("""
                SELECT COUNT(*) AS active_count
                FROM bookings
                WHERE class_id = :id
                  AND status IN ('Pending', 'Confirmed', 'Attended')
            """), {'id': class_id}).first()
            active_count = enrolled_row.active_count if enrolled_row else 0
            if capacity < active_count:
                flash(
                    f'Capacity cannot be lower than the {active_count} active booking(s) already enrolled.',
                    'error'
                )
                return return_to_list()

            connection.execute(text("""
                UPDATE classes
                SET title = :title,
                    capacity = :capacity,
                    room_number = :room_number,
                    starts_at = :starts_at,
                    ends_at = :ends_at,
                    updated_at = NOW()
                WHERE id = :id
            """), {
                'id': class_id,
                'title': title,
                'capacity': capacity,
                'room_number': room_number,
                'starts_at': starts_at,
                'ends_at': ends_at
            })

    except SQLAlchemyError:
        current_app.logger.exception('Could not update class')
        flash('Database error: class was not updated.', 'error')
        return return_to_list()

    flash('Scheduled class updated successfully.', 'success')
    return return_to_list()


# DEACTIVATE SCHEDULED CLASS (SOFT DELETE)
@classes_bp.route('/<int:class_id>/deactivate', methods=['POST'])
def deactivate_class(class_id):
    filter_mode = request.form.get('filter', 'all')

    if filter_mode not in ('all', 'room1b'):
        filter_mode = 'all'

    try:
        with engine.begin() as connection:
            result = connection.execute(text("""
                UPDATE classes
                SET is_active = 0,
                    updated_at = NOW()
                WHERE id = :id
                  AND is_active = 1
            """), {'id': class_id})

            changed = result.rowcount

    except SQLAlchemyError:
        current_app.logger.exception('Could not deactivate class')
        flash('Database error: class was not deactivated.', 'error')
        return redirect(url_for(
            'classes.list_classes', filter=filter_mode
        ))

    if changed == 0:
        flash('Class not found or already inactive.', 'error')
    else:
        flash('Scheduled class deactivated successfully.', 'success')

    return redirect(url_for(
        'classes.list_classes', filter=filter_mode
    ))
