from flask import Blueprint
from app.controllers.report_lost_controller import ReportLostController


class ReportLostRoutes:

    def __init__(self):
        self.bp = Blueprint("report_lost", __name__)
        self.controller = ReportLostController()

    def register(self):
        self.bp.route("/report/lost")(self.controller.index)

        return self.bp