from flask import Blueprint
from app.controllers.report_found_controller import ReportFoundController


class ReportFoundRoutes:

    def __init__(self):
        self.bp = Blueprint("report_found", __name__)
        self.controller = ReportFoundController()

    def register(self):
        self.bp.route("/report/found")(self.controller.index)

        return self.bp