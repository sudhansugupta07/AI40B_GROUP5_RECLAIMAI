"""Week 1-2 features registration. Same style as your other routes: XRoutes().register()."""
from app.routes.roles_routes import RolesRoutes
from app.routes.matching_routes import MatchingRoutes
from app.routes.attribute_extraction_routes import AttributeExtractionRoutes
from app.controllers.roles_controller import forbidden, current_role

ALL = (RolesRoutes, MatchingRoutes, AttributeExtractionRoutes)


def register_new_features(app):
    app.config.setdefault("RC_DEMO_MODE", True)        # set False in config.py for real use
    for route_cls in ALL:
        app.register_blueprint(route_cls().register())
    app.register_error_handler(403, forbidden)

    @app.context_processor
    def inject_role_info():                            # available in base.html + every template
        return {"current_role": current_role()}
