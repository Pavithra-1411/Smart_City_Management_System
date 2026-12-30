from app.models.db import execute_query, query_all, query_one


def get_user_by_email(email: str):
    return query_one(
        """
        SELECT u.*, d.name AS department_name
        FROM users u
        LEFT JOIN departments d ON u.department_id = d.id
        WHERE u.email = %s
        """,
        (email,),
    )


def get_user_by_id(user_id: int):
    return query_one(
        """
        SELECT u.id, u.full_name, u.email, u.phone, u.role, u.department_id, u.is_active, u.created_at,
               d.name AS department_name
        FROM users u
        LEFT JOIN departments d ON u.department_id = d.id
        WHERE u.id = %s
        """,
        (user_id,),
    )


def create_user(full_name: str, email: str, password_hash: str, phone: str, role: str = "citizen", department_id=None):
    return execute_query(
        """
        INSERT INTO users (full_name, email, password_hash, phone, role, department_id)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (full_name, email, password_hash, phone, role, department_id),
    )


def list_users_by_role(role: str | None = None, department_id: int | None = None):
    sql = """
        SELECT u.id, u.full_name, u.email, u.phone, u.role, u.department_id, u.is_active, u.created_at,
               d.name AS department_name
        FROM users u
        LEFT JOIN departments d ON u.department_id = d.id
        WHERE 1=1
    """
    params = []
    if role:
        sql += " AND u.role = %s"
        params.append(role)
    if department_id is not None:
        sql += " AND u.department_id = %s"
        params.append(department_id)
    sql += " ORDER BY u.created_at DESC"
    return query_all(sql, tuple(params))


def toggle_user_active(user_id: int, is_active: bool):
    execute_query("UPDATE users SET is_active = %s WHERE id = %s", (is_active, user_id))


def list_departments():
    return query_all("SELECT * FROM departments ORDER BY name ASC")


def create_department(name: str, description: str = ""):
    return execute_query(
        "INSERT INTO departments (name, description) VALUES (%s, %s)",
        (name, description),
    )


def list_categories():
    return query_all(
        """
        SELECT c.*, d.name AS department_name
        FROM complaint_categories c
        LEFT JOIN departments d ON c.default_department_id = d.id
        ORDER BY c.id ASC
        """
    )


def get_category_by_id(category_id: int):
    return query_one("SELECT * FROM complaint_categories WHERE id = %s", (category_id,))


def get_category_by_name(name: str):
    return query_one("SELECT * FROM complaint_categories WHERE name = %s", (name,))
