import os
from flask import Flask, jsonify, render_template
from app.config import Config
from app.models import db
from app.models.notification import unread_count
from app.services.auth_service import get_current_user


def create_app(config_class=Config):
    """Application factory for the Smart City Management System."""
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )
    app.config.from_object(config_class)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    db.init_app(app)

    from app.routes.auth import auth_bp
    from app.routes.citizen import citizen_bp
    from app.routes.admin import admin_bp
    from app.routes.officer import officer_bp
    from app.routes.worker import worker_bp
    from app.routes.api import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(citizen_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(officer_bp)
    app.register_blueprint(worker_bp)
    app.register_blueprint(api_bp)

    @app.context_processor
    def inject_user_context():
        user = get_current_user()
        notifications_unread = 0
        if user:
            try:
                notifications_unread = unread_count(user["id"])
            except Exception:
                notifications_unread = 0
        return {"current_user": user, "unread_count": notifications_unread}

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/api/health")
    def health_check():
        return jsonify({"status": "ok", "service": "Smart City Management System"}), 200

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(error):
        return render_template("errors/500.html"), 500

    return app
