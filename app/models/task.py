from app.models.db import execute_query, query_all, query_one


def create_task(complaint_id: int, assigned_by: int, worker_id: int):
    return execute_query(
        """
        INSERT INTO tasks (complaint_id, assigned_by, worker_id, status)
        VALUES (%s, %s, %s, 'Assigned')
        """,
        (complaint_id, assigned_by, worker_id),
    )


def get_task_by_id(task_id: int):
    return query_one(
        """
        SELECT t.*, c.tracking_code, c.title AS complaint_title, c.description AS complaint_description,
               c.location, c.priority, c.image_path AS complaint_image, c.status AS complaint_status,
               w.full_name AS worker_name, a.full_name AS assigned_by_name
        FROM tasks t
        JOIN complaints c ON t.complaint_id = c.id
        JOIN users w ON t.worker_id = w.id
        JOIN users a ON t.assigned_by = a.id
        WHERE t.id = %s
        """,
        (task_id,),
    )


def list_tasks_for_worker(worker_id: int):
    return query_all(
        """
        SELECT t.*, c.tracking_code, c.title AS complaint_title, c.location,
               c.priority, c.status AS complaint_status
        FROM tasks t
        JOIN complaints c ON t.complaint_id = c.id
        WHERE t.worker_id = %s
        ORDER BY t.assigned_at DESC
        """,
        (worker_id,),
    )


def list_tasks_for_complaint(complaint_id: int):
    return query_all(
        """
        SELECT t.*, w.full_name AS worker_name, a.full_name AS assigned_by_name
        FROM tasks t
        JOIN users w ON t.worker_id = w.id
        JOIN users a ON t.assigned_by = a.id
        WHERE t.complaint_id = %s
        ORDER BY t.assigned_at DESC
        """,
        (complaint_id,),
    )


def update_task_progress(task_id: int, status: str, worker_notes: str, completion_image_path: str | None = None):
    if status == "Completed":
        execute_query(
            """
            UPDATE tasks
            SET status = %s,
                worker_notes = %s,
                completion_image_path = COALESCE(%s, completion_image_path),
                completed_at = NOW()
            WHERE id = %s
            """,
            (status, worker_notes, completion_image_path, task_id),
        )
    else:
        execute_query(
            """
            UPDATE tasks
            SET status = %s,
                worker_notes = %s,
                completion_image_path = COALESCE(%s, completion_image_path)
            WHERE id = %s
            """,
            (status, worker_notes, completion_image_path, task_id),
        )


def verify_task(task_id: int, status: str):
    execute_query("UPDATE tasks SET status = %s WHERE id = %s", (status, task_id))
