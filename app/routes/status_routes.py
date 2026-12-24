from flask import Blueprint
from app.controllers.roles_controller import AccessControl
from app.controllers.status_controller import StatusController


class StatusRoutes:

    def __init__(self):
        self.bp = Blueprint("status", __name__)
        self.controller = StatusController()
        self.access = AccessControl()

    def register(self):
        self.bp.route("/status")(self.access.login_required(self.controller.index))
        return self.bp
