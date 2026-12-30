from app.models.db import execute_query, query_all, query_one


def create_notification(user_id: int, message: str, complaint_id: int | None = None):
    return execute_query(
        """
        INSERT INTO notifications (user_id, complaint_id, message)
        VALUES (%s, %s, %s)
        """,
        (user_id, complaint_id, message),
    )


def list_user_notifications(user_id: int, limit: int = 20):
    return query_all(
        """
        SELECT n.*, c.tracking_code
        FROM notifications n
        LEFT JOIN complaints c ON n.complaint_id = c.id
        WHERE n.user_id = %s
        ORDER BY n.created_at DESC
        LIMIT %s
        """,
        (user_id, limit),
    )


def unread_count(user_id: int) -> int:
    row = query_one(
        "SELECT COUNT(*) AS cnt FROM notifications WHERE user_id = %s AND is_read = FALSE",
        (user_id,),
    )
    return row["cnt"] if row else 0


def mark_notification_read(notification_id: int, user_id: int):
    execute_query(
        "UPDATE notifications SET is_read = TRUE WHERE id = %s AND user_id = %s",
        (notification_id, user_id),
    )


def mark_all_read(user_id: int):
    execute_query("UPDATE notifications SET is_read = TRUE WHERE user_id = %s", (user_id,))
