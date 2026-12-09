from app.routes.roles_routes import RolesRoutes
from app.routes.matching_routes import MatchingRoutes
from app.routes.attribute_extraction_routes import AttributeExtractionRoutes
from app.routes.duplicate_routes import DuplicateRoutes
from app.routes.moderation_routes import ModerationRoutes
from app.routes.recovery_points_routes import RecoveryPointsRoutes
from app.routes.photo_compare_routes import PhotoCompareRoutes
from app.routes.notification_routes import NotificationRoutes
from app.routes.verification_routes import VerificationRoutes
from app.controllers.roles_controller import RolesController, AccessControl
from app.controllers.notification_controller import NotificationController


class NewFeatures:
    """Registers the week 1-3 features (matching, roles, attributes + all Sprint 3 pages) in one call."""

    def __init__(self):
        self.routes = [
            RolesRoutes(), MatchingRoutes(), AttributeExtractionRoutes(),                    # weeks 1-2
            DuplicateRoutes(), ModerationRoutes(), RecoveryPointsRoutes(),                   # Sprint 3
            PhotoCompareRoutes(), NotificationRoutes(), VerificationRoutes(),
        ]
        self.roles_controller = RolesController()
        self.notifications = NotificationController()
        self.access = AccessControl()

    def _template_context(self):
        """Makes `current_role` and `unread_alerts` available in every template (base.html, dashboard.html)."""
        return {"current_role": self.access.current_role(), "unread_alerts": self.notifications.unread_count()}

    def register(self, app):
        app.config.setdefault("RC_DEMO_MODE", True)        # set to False in config.py for real use

        for route in self.routes:
            app.register_blueprint(route.register())

        app.register_error_handler(403, self.roles_controller.forbidden)
        app.context_processor(self._template_context)