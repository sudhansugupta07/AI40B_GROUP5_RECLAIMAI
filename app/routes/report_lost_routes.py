from flask import Blueprint
from app.controllers.report_lost_controller import ReportLostController
from app.controllers.roles_controller import AccessControl


class ReportLostRoutes:

    def __init__(self):
        self.bp = Blueprint("report_lost", __name__)
        self.controller = ReportLostController()
        self.access = AccessControl()

    def register(self):
        owners = self.access.role_required("user", "admin")

        self.bp.route("/report/lost")(owners(self.controller.index))
        self.bp.route("/report/lost", methods=["POST"], endpoint="submit")(owners(self.controller.submit))

        return self.bp