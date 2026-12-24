from flask import Blueprint
from app.controllers.analytics_controller import AnalyticsController
from app.controllers.roles_controller import AccessControl


class AnalyticsRoutes:

    def __init__(self):
        self.bp = Blueprint("analytics", __name__)
        self.controller = AnalyticsController()
        self.access = AccessControl()

    def register(self):
        reviewers = self.access.role_required("staff", "admin")

        self.bp.route("/analytics")(reviewers(self.controller.index))
        self.bp.route("/analytics/export.csv")(reviewers(self.controller.export))

        return self.bp
    