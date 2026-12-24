from flask import Blueprint
from app.controllers.matching_controller import MatchingController
from app.controllers.roles_controller import AccessControl


class MatchingRoutes:

    def __init__(self):
        self.bp = Blueprint("matching", __name__)
        self.controller = MatchingController()
        self.access = AccessControl()

    def register(self):
        login_required = self.access.login_required

        self.bp.route("/matching")(login_required(self.controller.index))
        self.bp.route("/matching/rematch", methods=["POST"])(login_required(self.controller.rematch))
        self.bp.route("/matching/dismiss", methods=["POST"])(login_required(self.controller.dismiss))

        admin_only = self.access.role_required("admin")
        self.bp.route("/matching/settings")(admin_only(self.controller.settings))
        self.bp.route("/matching/settings", methods=["POST"], endpoint="save_settings")(admin_only(self.controller.save_settings))

        return self.bp
    