from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from app.models.user import create_user, get_user_by_email
from app.services.auth_service import (
    clear_user_session,
    get_current_user,
    get_dashboard_endpoint,
    hash_password,
    set_user_session,
    verify_password,
)

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if get_current_user():
        return redirect(url_for(get_dashboard_endpoint(get_current_user()["role"])))

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        if not email or not password:
            flash("Email and password are required.", "danger")
            return render_template("auth/login.html"), 400

        user = get_user_by_email(email)
        if not user or not verify_password(user["password_hash"], password):
            flash("Invalid email or password.", "danger")
            return render_template("auth/login.html"), 401

        if not user["is_active"]:
            flash("Your account is deactivated. Contact the administrator.", "danger")
            return render_template("auth/login.html"), 403

        set_user_session(user)
        flash(f"Welcome back, {user['full_name']}!", "success")
        return redirect(url_for(get_dashboard_endpoint(user["role"])))

    return render_template("auth/login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if get_current_user():
        return redirect(url_for(get_dashboard_endpoint(get_current_user()["role"])))

    if request.method == "POST":
        full_name = (request.form.get("full_name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        phone = (request.form.get("phone") or "").strip()
        password = request.form.get("password") or ""

        if not full_name or not email or len(password) < 6:
            flash("Please provide full name, valid email, and password (min 6 chars).", "danger")
            return render_template("auth/register.html"), 400

        if get_user_by_email(email):
            flash("An account with this email already exists.", "warning")
            return render_template("auth/register.html"), 409

        create_user(full_name, email, hash_password(password), phone, role="citizen")
        flash("Registration successful! Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html")


@auth_bp.route("/logout")
def logout():
    clear_user_session()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/api/auth/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    user = get_user_by_email(email)
    if not user or not verify_password(user["password_hash"], password):
        return jsonify({"error": "Invalid credentials"}), 401
    if not user["is_active"]:
        return jsonify({"error": "Account deactivated"}), 403
    set_user_session(user)
    return jsonify({"message": "Login successful", "role": user["role"], "user_id": user["id"]}), 200


@auth_bp.route("/api/auth/register", methods=["POST"])
def api_register():
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    phone = (data.get("phone") or "").strip()
    password = data.get("password") or ""
    if not full_name or not email or len(password) < 6:
        return jsonify({"error": "Invalid input"}), 400
    if get_user_by_email(email):
        return jsonify({"error": "Email already registered"}), 409
    user_id = create_user(full_name, email, hash_password(password), phone, role="citizen")
    return jsonify({"message": "Registered successfully", "user_id": user_id}), 201
