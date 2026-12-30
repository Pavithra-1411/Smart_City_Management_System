from flask import Blueprint, flash, redirect, render_template, request, url_for
from app.models.complaint import update_complaint_status
from app.models.notification import create_notification
from app.models.task import get_task_by_id, list_tasks_for_worker, update_task_progress
from app.services.auth_service import get_current_user, role_required
from app.services.upload_service import save_uploaded_image

worker_bp = Blueprint("worker", __name__, url_prefix="/worker")


@worker_bp.route("/dashboard")
@role_required("worker")
def dashboard():
    user = get_current_user()
    tasks = list_tasks_for_worker(user["id"])
    return render_template("worker/dashboard.html", tasks=tasks)


@worker_bp.route("/tasks/<int:task_id>")
@role_required("worker")
def task_detail(task_id):
    user = get_current_user()
    task = get_task_by_id(task_id)
    if not task or task["worker_id"] != user["id"]:
        flash("Task not found.", "danger")
        return redirect(url_for("worker.dashboard"))
    return render_template("worker/task_detail.html", task=task)


@worker_bp.route("/tasks/<int:task_id>/update", methods=["POST"])
@role_required("worker")
def update_task(task_id):
    user = get_current_user()
    task = get_task_by_id(task_id)
    if not task or task["worker_id"] != user["id"]:
        flash("Task not found.", "danger")
        return redirect(url_for("worker.dashboard"))

    status = request.form.get("status")
    notes = (request.form.get("worker_notes") or "").strip()
    if status not in ("In Progress", "Completed"):
        flash("Invalid task status.", "danger")
        return redirect(url_for("worker.task_detail", task_id=task_id))

    completion_image = None
    if "completion_image" in request.files and request.files["completion_image"].filename:
        try:
            completion_image = save_uploaded_image(request.files["completion_image"])
        except ValueError as exc:
            flash(str(exc), "danger")
            return redirect(url_for("worker.task_detail", task_id=task_id))

    update_task_progress(task_id, status, notes, completion_image)
    if status == "In Progress":
        update_complaint_status(task["complaint_id"], "In Progress", user["id"], "Field work started")
    elif status == "Completed":
        update_complaint_status(
            task["complaint_id"],
            "In Progress",
            user["id"],
            "Field work completed; awaiting officer verification",
        )
        create_notification(
            task["assigned_by"],
            f"Task #{task_id} for {task['tracking_code']} marked Completed and ready for verification.",
            task["complaint_id"],
        )

    flash(f"Task updated to {status}.", "success")
    return redirect(url_for("worker.task_detail", task_id=task_id))
