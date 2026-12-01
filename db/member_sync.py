from sqlalchemy import text


def sync_member_status(connection, member_id):
    """
    Sets member_status to 'Active' if the member has at least one Active
    subscription with end_date >= CURDATE(), otherwise sets it to 'Inactive'.
    Only updates the row when the status actually changes.
    """
    has_active = connection.execute(
        text("""
            SELECT 1
            FROM membership_subscriptions
            WHERE member_id = :member_id
              AND status = 'Active'
              AND end_date >= CURDATE()
            LIMIT 1
        """),
        {'member_id': member_id}
    ).fetchone() is not None

    target_status = 'Active' if has_active else 'Inactive'

    connection.execute(
        text("""
            UPDATE members
            SET member_status = :target_status,
                updated_at = NOW()
            WHERE id = :member_id
              AND member_status <> :target_status
        """),
        {'member_id': member_id, 'target_status': target_status}
    )


def expire_overdue_subscriptions(connection):
    """
    Finds all members with Active subscriptions whose end_date < CURDATE(),
    transitions those subscriptions to 'Expired', and recalculates each
    affected member's member_status.
    """
    expired_members = connection.execute(
        text("""
            SELECT DISTINCT member_id
            FROM membership_subscriptions
            WHERE status = 'Active' AND end_date < CURDATE()
        """)
    ).fetchall()

    if not expired_members:
        return

    connection.execute(
        text("""
            UPDATE membership_subscriptions
            SET status = 'Expired', updated_at = NOW()
            WHERE status = 'Active' AND end_date < CURDATE()
        """)
    )

    for row in expired_members:
        sync_member_status(connection, row.member_id)
