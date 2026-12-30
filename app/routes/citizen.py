from flask import Blueprint, flash, redirect, render_template, request, url_for
from app.models.complaint import (
    create_complaint,
    get_complaint_by_id,
    get_complaint_history,
    list_complaints,
)
from app.models.feedback import create_feedback, get_feedback_for_complaint
from app.models.notification import create_notification, list_user_notifications, mark_all_read
from app.models.task import list_tasks_for_complaint
from app.models.user import get_category_by_id, get_category_by_name, list_categories
from app.services.auth_service import get_current_user, role_required
from app.services.rule_engine import classify_complaint
from app.services.upload_service import save_uploaded_image

citizen_bp = Blueprint("citizen", __name__, url_prefix="/citizen")


@citizen_bp.route("/dashboard")
@role_required("citizen")
def dashboard():
    user = get_current_user()
    status_filter = request.args.get("status") or None
    search = (request.args.get("search") or "").strip() or None
    complaints = list_complaints(citizen_id=user["id"], status=status_filter, search=search)
    notifications = list_user_notifications(user["id"], limit=10)
    return render_template(
        "citizen/dashboard.html",
        complaints=complaints,
        notifications=notifications,
        status_filter=status_filter,
        search=search or "",
    )


@citizen_bp.route("/complaints/new", methods=["GET", "POST"])
@role_required("citizen")
def new_complaint():
    user = get_current_user()
    categories = list_categories()

    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        description = (request.form.get("description") or "").strip()
        location = (request.form.get("location") or "").strip()
        category_id = request.form.get("category_id")
        auto_classify = request.form.get("auto_classify") == "on"

        if not title or not description or not location:
            flash("Title, description, and location are required.", "danger")
            return render_template("citizen/new_complaint.html", categories=categories), 400

        selected_cat = get_category_by_id(int(category_id)) if category_id else None
        selected_name = selected_cat["name"] if selected_cat else None
        rules_result = classify_complaint(title, description, selected_name)

        if auto_classify or not selected_cat:
            matched_cat = get_category_by_name(rules_result["suggested_category"])
            final_cat = matched_cat or selected_cat or categories[0]
        else:
            final_cat = selected_cat

        image_path = None
        if "image" in request.files and request.files["image"].filename:
            try:
                image_path = save_uploaded_image(request.files["image"])
            except ValueError as exc:
                flash(str(exc), "danger")
                return render_template("citizen/new_complaint.html", categories=categories), 400

        complaint_id, tracking_code = create_complaint(
            citizen_id=user["id"],
            category_id=final_cat["id"],
            department_id=final_cat.get("default_department_id"),
            title=title,
            description=description,
            location=location,
            image_path=image_path,
            priority=rules_result["priority"],
        )
        create_notification(
            user["id"],
            f"Complaint {tracking_code} submitted (Priority: {rules_result['priority']}).",
            complaint_id,
        )
        flash(f"Complaint submitted! Tracking Code: {tracking_code}", "success")
        return redirect(url_for("citizen.complaint_detail", complaint_id=complaint_id))

    return render_template("citizen/new_complaint.html", categories=categories)


@citizen_bp.route("/complaints/<int:complaint_id>")
@role_required("citizen")
def complaint_detail(complaint_id):
    user = get_current_user()
    complaint = get_complaint_by_id(complaint_id)
    if not complaint or complaint["citizen_id"] != user["id"]:
        flash("Complaint not found.", "danger")
        return redirect(url_for("citizen.dashboard"))

    history = get_complaint_history(complaint_id)
    tasks = list_tasks_for_complaint(complaint_id)
    feedback = get_feedback_for_complaint(complaint_id)
    return render_template(
        "shared/complaint_detail.html",
        complaint=complaint,
        history=history,
        tasks=tasks,
        feedback=feedback,
    )


@citizen_bp.route("/complaints/<int:complaint_id>/feedback", methods=["POST"])
@role_required("citizen")
def submit_feedback(complaint_id):
    user = get_current_user()
    complaint = get_complaint_by_id(complaint_id)
    if not complaint or complaint["citizen_id"] != user["id"]:
        flash("Complaint not found.", "danger")
        return redirect(url_for("citizen.dashboard"))

    if complaint["status"] != "Resolved":
        flash("Feedback can only be submitted after the complaint is resolved.", "warning")
        return redirect(url_for("citizen.complaint_detail", complaint_id=complaint_id))

    if get_feedback_for_complaint(complaint_id):
        flash("Feedback has already been submitted for this complaint.", "info")
        return redirect(url_for("citizen.complaint_detail", complaint_id=complaint_id))

    rating = int(request.form.get("rating", 5))
    rating = max(1, min(5, rating))
    comments = (request.form.get("comments") or "").strip()
    create_feedback(complaint_id, user["id"], rating, comments)
    flash("Thank you for your feedback!", "success")
    return redirect(url_for("citizen.complaint_detail", complaint_id=complaint_id))


@citizen_bp.route("/notifications/read", methods=["POST"])
@role_required("citizen")
def mark_notifications_read():
    mark_all_read(get_current_user()["id"])
    flash("Notifications marked as read.", "info")
    return redirect(url_for("citizen.dashboard"))
