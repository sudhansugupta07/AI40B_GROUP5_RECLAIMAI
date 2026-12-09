from app.routes.roles_routes import RolesRoutes
from app.routes.matching_routes import MatchingRoutes
from app.routes.attribute_extraction_routes import AttributeExtractionRoutes
from app.controllers.roles_controller import RolesController, AccessControl


class NewFeatures:
    """Registers the week 1-2 features (matching, roles, attribute extraction) in one call."""

    def __init__(self):
        self.routes = [RolesRoutes(), MatchingRoutes(), AttributeExtractionRoutes()]
        self.roles_controller = RolesController()
        self.access = AccessControl()

    def _role_context(self):
        """Makes `current_role` available in every template (base.html, dashboard.html)."""
        return {"current_role": self.access.current_role()}

    def register(self, app):
        app.config.setdefault("RC_DEMO_MODE", True)        # set to False in config.py for real use

        for route in self.routes:
            app.register_blueprint(route.register())

        app.register_error_handler(403, self.roles_controller.forbidden)
        app.context_processor(self._role_context)
