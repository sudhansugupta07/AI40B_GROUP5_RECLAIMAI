from flask import Blueprint
from app.controllers.report_found_controller import ReportFoundController
from app.controllers.roles_controller import AccessControl


class ReportFoundRoutes:

    def __init__(self):
        self.bp = Blueprint("report_found", __name__)
        self.controller = ReportFoundController()
        self.access = AccessControl()

    def register(self):
        finders = self.access.role_required("finder", "admin")

        self.bp.route("/report/found")(finders(self.controller.index))
        self.bp.route("/report/found", methods=["POST"], endpoint="submit")(finders(self.controller.submit))

        return self.bp
