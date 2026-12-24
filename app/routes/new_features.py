from app.routes.roles_routes import RolesRoutes
from app.routes.matching_routes import MatchingRoutes
from app.routes.attribute_extraction_routes import AttributeExtractionRoutes
from importlib import import_module
from flask import Blueprint, session
from app.routes.notification_routes import NotificationRoutes
from app.routes.verification_routes import VerificationRoutes
from app.routes.claims_routes import ClaimsRoutes
from app.routes.trust_routes import TrustRoutes
from app.routes.vault_routes import VaultRoutes
from app.routes.map_routes import MapRoutes
from app.routes.analytics_routes import AnalyticsRoutes
from app.routes.status_routes import StatusRoutes
from app.routes.qr_routes import QrRoutes
from app.controllers.roles_controller import RolesController, AccessControl
from app.controllers.notification_controller import NotificationController


def _optional_routes(module, class_name, blueprint_name):
    """Load a routes class if its file exists; otherwise return a placeholder so nav links still work."""
    try:
        return getattr(import_module(f"app.routes.{module}"), class_name)()
    except ModuleNotFoundError:
        class Placeholder:
            def register(self):
                bp = Blueprint(blueprint_name, f"placeholder_{blueprint_name}")
                bp.route(f"/{blueprint_name.replace('_', '-')}", endpoint="index")(
                    lambda: (f"The {blueprint_name.replace('_', ' ')} page is not installed in this project yet.", 200))
                return bp
        return Placeholder()


class NewFeatures:
    """Registers the week 1-4 features (matching, roles, attributes, Sprint 3 and Sprint 4 pages) in one call."""

    def __init__(self):
        self.routes = [
            RolesRoutes(), MatchingRoutes(), AttributeExtractionRoutes(),                    # weeks 1-2
            _optional_routes("duplicate_routes", "DuplicateRoutes", "duplicates"),           # Sprint 3
            _optional_routes("moderation_routes", "ModerationRoutes", "moderation"),
            _optional_routes("recovery_points_routes", "RecoveryPointsRoutes", "recovery_points"),
            _optional_routes("photo_compare_routes", "PhotoCompareRoutes", "photo_compare"),
            NotificationRoutes(), VerificationRoutes(),
            ClaimsRoutes(), VaultRoutes(), TrustRoutes(),                                    # Sprint 4
            MapRoutes(), AnalyticsRoutes(), StatusRoutes(), QrRoutes(),                      # Sprint 5
        ]
        self.roles_controller = RolesController()
        self.notifications = NotificationController()
        self.access = AccessControl()

    def _template_context(self):
        """Makes `current_role` and `unread_alerts` available in every template (base.html, dashboard.html)."""
        name = session.get("name", "")
        words = [w for w in name.split() if w]
        if len(words) >= 2:
            initials = words[0][0] + words[-1][0]
        else:
            initials = name[:2]
        return {"current_role": self.access.current_role(),
                "unread_alerts": self.notifications.unread_count() if session.get("user_id") else 0,
                "current_user_name": name, "user_initials": initials.upper() or "?"}

    def register(self, app):
        app.config.setdefault("RC_DEMO_MODE", False)        # set to False in config.py for real use

        for route in self.routes:
            app.register_blueprint(route.register())

        app.register_error_handler(403, self.roles_controller.forbidden)
        app.context_processor(self._template_context)