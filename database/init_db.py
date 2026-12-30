import os
import sys
import mysql.connector
from werkzeug.security import generate_password_hash

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from app.config import Config


def initialize_database():
    """Create database, tables, and default demo users."""
    schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
    with open(schema_path, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    conn = mysql.connector.connect(
        host=Config.MYSQL_HOST,
        port=Config.MYSQL_PORT,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
    )
    cursor = conn.cursor()
    for statement in [s.strip() for s in schema_sql.split(";") if s.strip()]:
        cursor.execute(statement)
    conn.commit()

    # Seed default demo users (password for all demo accounts: SmartCity@123)
    demo_hash = generate_password_hash("SmartCity@123")
    demo_users = [
        ("City Administrator", "admin@smartcity.gov", demo_hash, "9000000001", "admin", None),
        ("Sanitation Officer", "officer.waste@smartcity.gov", demo_hash, "9000000002", "officer", 1),
        ("Water Officer", "officer.water@smartcity.gov", demo_hash, "9000000003", "officer", 2),
        ("Field Worker One", "worker1@smartcity.gov", demo_hash, "9000000004", "worker", 1),
        ("Field Worker Two", "worker2@smartcity.gov", demo_hash, "9000000005", "worker", 2),
        ("Demo Citizen", "citizen@smartcity.gov", demo_hash, "9000000006", "citizen", None),
    ]
    cursor.execute(f"USE {Config.MYSQL_DATABASE}")
    for u in demo_users:
        cursor.execute(
            """
            INSERT IGNORE INTO users (full_name, email, password_hash, phone, role, department_id)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            u,
        )
    conn.commit()
    cursor.close()
    conn.close()
    print("Database initialized and demo users seeded successfully.")


if __name__ == "__main__":
    initialize_database()
