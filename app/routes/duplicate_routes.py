from flask import Blueprint
from app.controllers.duplicate_controller import DuplicateController
from app.controllers.roles_controller import AccessControl


class DuplicateRoutes:

    def __init__(self):
        self.bp = Blueprint("duplicates", __name__)
        self.controller = DuplicateController()
        self.access = AccessControl()

    def register(self):
        login_required = self.access.login_required
        reviewers = self.access.role_required("admin", "staff")

        self.bp.route("/duplicates")(login_required(self.controller.index))
        self.bp.route("/duplicates/<key>/decide", methods=["POST"])(reviewers(self.controller.decide))

        return self.bp