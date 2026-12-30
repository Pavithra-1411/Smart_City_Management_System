from functools import wraps
from flask import flash, jsonify, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash


def hash_password(password: str) -> str:
    """Hash a plaintext password securely."""
    return generate_password_hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """Verify a plaintext password against its stored hash."""
    return check_password_hash(password_hash, password)


def set_user_session(user: dict) -> None:
    """Store authenticated user details in Flask session."""
    session.clear()
    session["user_id"] = user["id"]
    session["full_name"] = user["full_name"]
    session["email"] = user["email"]
    session["role"] = user["role"]
    session["department_id"] = user.get("department_id")


def clear_user_session() -> None:
    """Clear the current user session."""
    session.clear()


def get_current_user() -> dict | None:
    """Return current session user info or None."""
    if "user_id" not in session:
        return None
    return {
        "id": session["user_id"],
        "full_name": session.get("full_name"),
        "email": session.get("email"),
        "role": session.get("role"),
        "department_id": session.get("department_id"),
    }


def get_dashboard_endpoint(role: str) -> str:
    """Map a user role to its dashboard route endpoint."""
    mapping = {
        "citizen": "citizen.dashboard",
        "admin": "admin.dashboard",
        "officer": "officer.dashboard",
        "worker": "worker.dashboard",
    }
    return mapping.get(role, "index")


def login_required(view_func):
    """Require an authenticated session for web or API routes."""
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            if request.path.startswith("/api/"):
                return jsonify({"error": "Authentication required"}), 401
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login"))
        return view_func(*args, **kwargs)

    return wrapped


def role_required(*allowed_roles):
    """Restrict access to users whose role is in allowed_roles."""
    def decorator(view_func):
        @wraps(view_func)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                if request.path.startswith("/api/"):
                    return jsonify({"error": "Authentication required"}), 401
                flash("Please log in to continue.", "warning")
                return redirect(url_for("auth.login"))

            user_role = session.get("role")
            if user_role not in allowed_roles:
                if request.path.startswith("/api/"):
                    return jsonify({"error": "Forbidden: insufficient permissions"}), 403
                flash("You do not have permission to access this page.", "danger")
                return redirect(url_for(get_dashboard_endpoint(user_role)))
            return view_func(*args, **kwargs)

        return wrapped

    return decorator
