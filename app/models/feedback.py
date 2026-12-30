from app.models.db import execute_query, query_all, query_one


def create_feedback(complaint_id: int, citizen_id: int, rating: int, comments: str):
    return execute_query(
        """
        INSERT INTO feedback (complaint_id, citizen_id, rating, comments)
        VALUES (%s, %s, %s, %s)
        """,
        (complaint_id, citizen_id, rating, comments),
    )


def get_feedback_for_complaint(complaint_id: int):
    return query_one(
        """
        SELECT f.*, u.full_name AS citizen_name
        FROM feedback f
        JOIN users u ON f.citizen_id = u.id
        WHERE f.complaint_id = %s
        """,
        (complaint_id,),
    )


def list_recent_feedback(limit: int = 20):
    return query_all(
        """
        SELECT f.*, c.tracking_code, c.title AS complaint_title, u.full_name AS citizen_name
        FROM feedback f
        JOIN complaints c ON f.complaint_id = c.id
        JOIN users u ON f.citizen_id = u.id
        ORDER BY f.created_at DESC
        LIMIT %s
        """,
        (limit,),
    )
