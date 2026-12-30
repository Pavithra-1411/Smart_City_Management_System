import uuid
from app.models.db import execute_query, query_all, query_one


def generate_tracking_code() -> str:
    return f"SC-{uuid.uuid4().hex[:8].upper()}"


def create_complaint(citizen_id: int, category_id: int, department_id: int | None,
                     title: str, description: str, location: str,
                     image_path: str | None, priority: str) -> tuple[int, str]:
    tracking_code = generate_tracking_code()
    complaint_id = execute_query(
        """
        INSERT INTO complaints
            (tracking_code, citizen_id, category_id, department_id, title, description, location, image_path, status, priority)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'Submitted', %s)
        """,
        (tracking_code, citizen_id, category_id, department_id, title, description, location, image_path, priority),
    )
    add_complaint_history(complaint_id, citizen_id, None, "Submitted", "Complaint submitted by citizen")
    return complaint_id, tracking_code


def add_complaint_history(complaint_id: int, changed_by: int | None, old_status: str | None, new_status: str, remarks: str = ""):
    execute_query(
        """
        INSERT INTO complaint_history (complaint_id, changed_by, old_status, new_status, remarks)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (complaint_id, changed_by, old_status, new_status, remarks),
    )


def get_complaint_by_id(complaint_id: int):
    return query_one(
        """
        SELECT c.*, cat.name AS category_name, d.name AS department_name,
               u.full_name AS citizen_name, u.email AS citizen_email, u.phone AS citizen_phone
        FROM complaints c
        JOIN complaint_categories cat ON c.category_id = cat.id
        LEFT JOIN departments d ON c.department_id = d.id
        JOIN users u ON c.citizen_id = u.id
        WHERE c.id = %s
        """,
        (complaint_id,),
    )


def list_complaints(citizen_id=None, department_id=None, status=None, priority=None, search=None):
    sql = """
        SELECT c.*, cat.name AS category_name, d.name AS department_name,
               u.full_name AS citizen_name
        FROM complaints c
        JOIN complaint_categories cat ON c.category_id = cat.id
        LEFT JOIN departments d ON c.department_id = d.id
        JOIN users u ON c.citizen_id = u.id
        WHERE 1=1
    """
    params = []
    if citizen_id is not None:
        sql += " AND c.citizen_id = %s"
        params.append(citizen_id)
    if department_id is not None:
        sql += " AND c.department_id = %s"
        params.append(department_id)
    if status:
        sql += " AND c.status = %s"
        params.append(status)
    if priority:
        sql += " AND c.priority = %s"
        params.append(priority)
    if search:
        sql += " AND (c.tracking_code LIKE %s OR c.title LIKE %s OR c.location LIKE %s)"
        like_term = f"%{search}%"
        params.extend([like_term, like_term, like_term])
    sql += " ORDER BY c.created_at DESC"
    return query_all(sql, tuple(params))


def update_complaint_status(complaint_id: int, new_status: str, changed_by: int, remarks: str = ""):
    current = query_one("SELECT status FROM complaints WHERE id = %s", (complaint_id,))
    old_status = current["status"] if current else None
    execute_query("UPDATE complaints SET status = %s WHERE id = %s", (new_status, complaint_id))
    add_complaint_history(complaint_id, changed_by, old_status, new_status, remarks)


def assign_complaint_department(complaint_id: int, department_id: int, changed_by: int):
    current = query_one("SELECT status FROM complaints WHERE id = %s", (complaint_id,))
    old_status = current["status"] if current else None
    new_status = "Under Review" if old_status in ("Submitted", "Reopened") else old_status
    execute_query(
        "UPDATE complaints SET department_id = %s, status = %s WHERE id = %s",
        (department_id, new_status, complaint_id),
    )
    add_complaint_history(complaint_id, changed_by, old_status, new_status, "Assigned to department")


def update_complaint_priority(complaint_id: int, priority: str, changed_by: int):
    current = query_one("SELECT status FROM complaints WHERE id = %s", (complaint_id,))
    status = current["status"] if current else "Under Review"
    execute_query("UPDATE complaints SET priority = %s WHERE id = %s", (priority, complaint_id))
    add_complaint_history(complaint_id, changed_by, status, status, f"Priority updated to {priority}")


def get_complaint_history(complaint_id: int):
    return query_all(
        """
        SELECT h.*, u.full_name AS actor_name, u.role AS actor_role
        FROM complaint_history h
        LEFT JOIN users u ON h.changed_by = u.id
        WHERE h.complaint_id = %s
        ORDER BY h.created_at ASC
        """,
        (complaint_id,),
    )


def get_dashboard_stats():
    return query_one(
        """
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN status IN ('Submitted', 'Under Review') THEN 1 ELSE 0 END) AS pending,
            SUM(CASE WHEN status IN ('Assigned', 'In Progress', 'Reopened') THEN 1 ELSE 0 END) AS ongoing,
            SUM(CASE WHEN status = 'Resolved' THEN 1 ELSE 0 END) AS resolved,
            SUM(CASE WHEN priority = 'Critical' AND status != 'Resolved' THEN 1 ELSE 0 END) AS critical_open
        FROM complaints
        """
    )


def get_category_counts():
    return query_all(
        """
        SELECT cat.name, COUNT(c.id) AS count
        FROM complaint_categories cat
        LEFT JOIN complaints c ON cat.id = c.category_id
        GROUP BY cat.id, cat.name
        ORDER BY count DESC
        """
    )


def get_department_stats():
    return query_all(
        """
        SELECT d.name,
               COUNT(c.id) AS total,
               SUM(CASE WHEN c.status = 'Resolved' THEN 1 ELSE 0 END) AS resolved,
               SUM(CASE WHEN c.status != 'Resolved' THEN 1 ELSE 0 END) AS open_count
        FROM departments d
        LEFT JOIN complaints c ON d.id = c.department_id
        GROUP BY d.id, d.name
        ORDER BY total DESC
        """
    )
