import csv
import io
from flask import Blueprint, Response, flash, redirect, render_template, request, url_for
from app.models.complaint import (
    assign_complaint_department,
    get_category_counts,
    get_complaint_by_id,
    get_complaint_history,
    get_dashboard_stats,
    get_department_stats,
    list_complaints,
)
from app.models.feedback import get_feedback_for_complaint, list_recent_feedback
from app.models.notification import create_notification
from app.models.task import list_tasks_for_complaint
from app.models.user import (
    create_department,
    create_user,
    get_user_by_email,
    list_departments,
    list_users_by_role,
    toggle_user_active,
)
from app.services.auth_service import get_current_user, hash_password, role_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/dashboard")
@role_required("admin")
def dashboard():
    status = request.args.get("status") or None
    priority = request.args.get("priority") or None
    department_id = request.args.get("department_id", type=int)
    search = (request.args.get("search") or "").strip() or None

    stats = get_dashboard_stats()
    category_counts = get_category_counts()
    department_stats = get_department_stats()
    complaints = list_complaints(
        department_id=department_id, status=status, priority=priority, search=search
    )
    departments = list_departments()
    recent_feedback = list_recent_feedback(limit=5)

    return render_template(
        "admin/dashboard.html",
        stats=stats,
        category_counts=category_counts,
        department_stats=department_stats,
        complaints=complaints,
        departments=departments,
        recent_feedback=recent_feedback,
        filters={"status": status, "priority": priority, "department_id": department_id, "search": search or ""},
    )


@admin_bp.route("/complaints/<int:complaint_id>")
@role_required("admin")
def complaint_detail(complaint_id):
    complaint = get_complaint_by_id(complaint_id)
    if not complaint:
        flash("Complaint not found.", "danger")
        return redirect(url_for("admin.dashboard"))
    return render_template(
        "shared/complaint_detail.html",
        complaint=complaint,
        history=get_complaint_history(complaint_id),
        tasks=list_tasks_for_complaint(complaint_id),
        feedback=get_feedback_for_complaint(complaint_id),
        departments=list_departments(),
    )


@admin_bp.route("/complaints/<int:complaint_id>/assign", methods=["POST"])
@role_required("admin")
def assign_department(complaint_id):
    user = get_current_user()
    department_id = request.form.get("department_id", type=int)
    complaint = get_complaint_by_id(complaint_id)
    if not complaint or not department_id:
        flash("Invalid complaint or department.", "danger")
        return redirect(url_for("admin.dashboard"))

    assign_complaint_department(complaint_id, department_id, user["id"])
    create_notification(
        complaint["citizen_id"],
        f"Your complaint {complaint['tracking_code']} is now Under Review and assigned to a department.",
        complaint_id,
    )
    flash("Complaint assigned to department.", "success")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/users")
@role_required("admin")
def manage_users():
    role_filter = request.args.get("role") or None
    users = list_users_by_role(role=role_filter)
    departments = list_departments()
    return render_template(
        "admin/users.html",
        users=users,
        departments=departments,
        role_filter=role_filter,
    )


@admin_bp.route("/users/create", methods=["POST"])
@role_required("admin")
def create_staff_user():
    full_name = (request.form.get("full_name") or "").strip()
    email = (request.form.get("email") or "").strip().lower()
    phone = (request.form.get("phone") or "").strip()
    role = request.form.get("role") or "officer"
    department_id = request.form.get("department_id", type=int)
    password = request.form.get("password") or "SmartCity@123"

    if not full_name or not email or role not in ("admin", "officer", "worker", "citizen"):
        flash("Invalid user details.", "danger")
        return redirect(url_for("admin.manage_users"))

    if get_user_by_email(email):
        flash("Email already exists.", "warning")
        return redirect(url_for("admin.manage_users"))

    create_user(full_name, email, hash_password(password), phone, role=role, department_id=department_id)
    flash(f"User {full_name} ({role}) created.", "success")
    return redirect(url_for("admin.manage_users"))


@admin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@role_required("admin")
def toggle_user(user_id):
    is_active = request.form.get("is_active") == "1"
    toggle_user_active(user_id, is_active)
    flash("User status updated.", "info")
    return redirect(url_for("admin.manage_users"))


@admin_bp.route("/departments/create", methods=["POST"])
@role_required("admin")
def add_department():
    name = (request.form.get("name") or "").strip()
    description = (request.form.get("description") or "").strip()
    if name:
        create_department(name, description)
        flash(f"Department '{name}' added.", "success")
    return redirect(url_for("admin.manage_users"))


@admin_bp.route("/reports/export")
@role_required("admin")
def export_report():
    complaints = list_complaints()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Tracking Code", "Title", "Category", "Department", "Priority", "Status", "Location", "Citizen", "Created At"])
    for c in complaints:
        writer.writerow([
            c["tracking_code"],
            c["title"],
            c["category_name"],
            c.get("department_name") or "Unassigned",
            c["priority"],
            c["status"],
            c["location"],
            c["citizen_name"],
            c["created_at"],
        ])
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=smart_city_complaints_report.csv"},
    )
