from flask import Blueprint
from app.controllers.roles_controller import AccessControl
from app.controllers.trust_controller import TrustController


class TrustRoutes:

    def __init__(self):
        self.bp = Blueprint("trust", __name__)
        self.controller = TrustController()
        self.access = AccessControl()

    def register(self):
        login = self.access.login_required

        self.bp.route("/profile")(login(self.controller.profile))
        self.bp.route("/users/<int:user_id>/trust")(login(self.controller.user_trust))

        return self.bp