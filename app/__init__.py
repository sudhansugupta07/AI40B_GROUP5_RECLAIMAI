import os
from flask import Flask, flash, redirect, url_for, request, session
from app.database import Database
from app.models.user_model import UserModel
from app.routes.auth_routes import AuthRoutes
from app.routes.report_lost_routes import ReportLostRoutes
from app.routes.report_found_routes import ReportFoundRoutes
from app.routes.ownership_routes import OwnershipRoutes
from app.routes.recovery_routes import RecoveryRoutes
from app.routes.ai_match_routes import AiMatchRoutes
from app.routes.search_routes import SearchRoutes
from app.routes.upload_routes import UploadRoutes
from app.routes.classification_routes import ClassificationRoutes
from app.routes.new_features import NewFeatures                    # NEW (week 1-2 features)

PUBLIC_ENDPOINTS = {"auth.home", "auth.login", "auth.register", "auth.forgot_password", "auth.reset_password", "qr.scan", "static"}
UNVERIFIED_ALLOWED = {"auth.verify_email", "auth.resend_code", "auth.logout", "static"}


def create_app():
    app = Flask(__name__)
    app.config.from_object("config")
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    app.teardown_appcontext(Database.close)

    @app.before_request
    def require_login():
        """Every page except login/register needs a logged-in session (typing /dashboard in the URL is not enough)."""
        if request.endpoint in PUBLIC_ENDPOINTS or request.endpoint is None:
            return None
        user = UserModel.find(session["user_id"]) if session.get("user_id") else None
        if not user:
            session.clear()
            return redirect(url_for("auth.login", next=request.path))
        if user["status"] == "suspended":
            session.clear()
            flash("Your account is suspended. Contact an administrator.", "error")
            return redirect(url_for("auth.login"))
        session["role"], session["name"] = user["role"], user["name"]       # role changes apply immediately
        if not user["email_verified"] and request.endpoint not in UNVERIFIED_ALLOWED:
            return redirect(url_for("auth.verify_email"))                  # the emailed code comes first
        return None

    app.register_blueprint(AuthRoutes().register())
    app.register_blueprint(ReportLostRoutes().register())
    app.register_blueprint(ReportFoundRoutes().register())
    app.register_blueprint(OwnershipRoutes().register())
    app.register_blueprint(RecoveryRoutes().register())
    app.register_blueprint(AiMatchRoutes().register())
    app.register_blueprint(SearchRoutes().register())
    app.register_blueprint(UploadRoutes().register())
    app.register_blueprint(ClassificationRoutes().register())
    NewFeatures().register(app)                                     # NEW (week 1-2 features)

    @app.errorhandler(413)
    def too_large(error):
        flash("Upload too large. Keep the total under 16 MB.", "error")
        return redirect(url_for("upload.index"))

    return app
