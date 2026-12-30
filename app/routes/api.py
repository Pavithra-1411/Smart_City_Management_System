from flask import Blueprint, jsonify, request
from app.models.complaint import get_complaint_by_id, get_dashboard_stats, list_complaints
from app.models.notification import list_user_notifications, unread_count
from app.services.auth_service import get_current_user, login_required
from app.services.rule_engine import classify_complaint

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.route("/classify", methods=["POST"])
@login_required
def preview_classification():
    data = request.get_json(silent=True) or {}
    result = classify_complaint(data.get("title", ""), data.get("description", ""))
    return jsonify(result), 200


@api_bp.route("/complaints", methods=["GET"])
@login_required
def api_list_complaints():
    user = get_current_user()
    if user["role"] == "citizen":
        rows = list_complaints(citizen_id=user["id"])
    elif user["role"] == "officer":
        rows = list_complaints(department_id=user.get("department_id"))
    else:
        rows = list_complaints()
    return jsonify({"complaints": rows}), 200


@api_bp.route("/complaints/<int:complaint_id>", methods=["GET"])
@login_required
def api_get_complaint(complaint_id):
    user = get_current_user()
    complaint = get_complaint_by_id(complaint_id)
    if not complaint:
        return jsonify({"error": "Not found"}), 404
    if user["role"] == "citizen" and complaint["citizen_id"] != user["id"]:
        return jsonify({"error": "Forbidden"}), 403
    return jsonify({"complaint": complaint}), 200


@api_bp.route("/notifications", methods=["GET"])
@login_required
def api_notifications():
    user = get_current_user()
    return jsonify({
        "unread_count": unread_count(user["id"]),
        "notifications": list_user_notifications(user["id"], limit=15),
    }), 200


@api_bp.route("/stats", methods=["GET"])
@login_required
def api_stats():
    return jsonify(get_dashboard_stats()), 200
