from flask import Blueprint, flash, redirect, render_template, request, url_for
from app.models.complaint import (
    get_complaint_by_id,
    get_complaint_history,
    list_complaints,
    update_complaint_priority,
    update_complaint_status,
)
from app.models.feedback import get_feedback_for_complaint
from app.models.notification import create_notification
from app.models.task import create_task, list_tasks_for_complaint, verify_task
from app.models.user import list_users_by_role
from app.services.auth_service import get_current_user, role_required

officer_bp = Blueprint("officer", __name__, url_prefix="/officer")


@officer_bp.route("/dashboard")
@role_required("officer")
def dashboard():
    user = get_current_user()
    dept_id = user.get("department_id")
    status = request.args.get("status") or None
    priority = request.args.get("priority") or None
    complaints = list_complaints(department_id=dept_id, status=status, priority=priority)
    workers = list_users_by_role(role="worker", department_id=dept_id)
    return render_template(
        "officer/dashboard.html",
        complaints=complaints,
        workers=workers,
        status_filter=status,
        priority_filter=priority,
    )


@officer_bp.route("/complaints/<int:complaint_id>")
@role_required("officer")
def complaint_detail(complaint_id):
    user = get_current_user()
    complaint = get_complaint_by_id(complaint_id)
    if not complaint or (user.get("department_id") and complaint.get("department_id") != user["department_id"]):
        flash("Complaint not found in your department.", "danger")
        return redirect(url_for("officer.dashboard"))

    workers = list_users_by_role(role="worker", department_id=user.get("department_id"))
    return render_template(
        "shared/complaint_detail.html",
        complaint=complaint,
        history=get_complaint_history(complaint_id),
        tasks=list_tasks_for_complaint(complaint_id),
        feedback=get_feedback_for_complaint(complaint_id),
        workers=workers,
    )


@officer_bp.route("/complaints/<int:complaint_id>/priority", methods=["POST"])
@role_required("officer")
def set_priority(complaint_id):
    user = get_current_user()
    priority = request.form.get("priority")
    if priority not in ("Low", "Medium", "High", "Critical"):
        flash("Invalid priority level.", "danger")
        return redirect(url_for("officer.complaint_detail", complaint_id=complaint_id))

    update_complaint_priority(complaint_id, priority, user["id"])
    flash(f"Priority updated to {priority}.", "success")
    return redirect(url_for("officer.complaint_detail", complaint_id=complaint_id))


@officer_bp.route("/complaints/<int:complaint_id>/assign-worker", methods=["POST"])
@role_required("officer")
def assign_worker(complaint_id):
    user = get_current_user()
    worker_id = request.form.get("worker_id", type=int)
    complaint = get_complaint_by_id(complaint_id)
    if not complaint or not worker_id:
        flash("Please select a valid field worker.", "danger")
        return redirect(url_for("officer.complaint_detail", complaint_id=complaint_id))

    create_task(complaint_id, user["id"], worker_id)
    update_complaint_status(complaint_id, "Assigned", user["id"], "Task assigned to field worker")
    create_notification(worker_id, f"New task assigned for complaint {complaint['tracking_code']}.", complaint_id)
    create_notification(
        complaint["citizen_id"],
        f"A field worker has been assigned to your complaint {complaint['tracking_code']}.",
        complaint_id,
    )
    flash("Task assigned to field worker.", "success")
    return redirect(url_for("officer.complaint_detail", complaint_id=complaint_id))


@officer_bp.route("/complaints/<int:complaint_id>/verify", methods=["POST"])
@role_required("officer")
def verify_resolution(complaint_id):
    user = get_current_user()
    decision = request.form.get("decision")
    task_id = request.form.get("task_id", type=int)
    remarks = (request.form.get("remarks") or "").strip()
    complaint = get_complaint_by_id(complaint_id)
    if not complaint:
        flash("Complaint not found.", "danger")
        return redirect(url_for("officer.dashboard"))

    if decision == "approve":
        if task_id:
            verify_task(task_id, "Verified")
        update_complaint_status(complaint_id, "Resolved", user["id"], remarks or "Resolution verified by officer")
        create_notification(
            complaint["citizen_id"],
            f"Your complaint {complaint['tracking_code']} has been Resolved. Please share your feedback.",
            complaint_id,
        )
        flash("Complaint marked as Resolved.", "success")
    else:
        if task_id:
            verify_task(task_id, "Rejected")
        update_complaint_status(complaint_id, "Reopened", user["id"], remarks or "Reopened for further work")
        create_notification(
            complaint["citizen_id"],
            f"Your complaint {complaint['tracking_code']} was reopened for additional work.",
            complaint_id,
        )
        flash("Complaint reopened.", "warning")

    return redirect(url_for("officer.complaint_detail", complaint_id=complaint_id))
