import os
from flask import Flask, flash, redirect, url_for
from app.database import Database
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


def create_app():
    app = Flask(__name__)
    app.config.from_object("config")
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    app.teardown_appcontext(Database.close)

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