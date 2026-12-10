from flask import Blueprint
from app.controllers.auth_controller import AuthController
from app.controllers.roles_controller import AccessControl


class AuthRoutes:

    def __init__(self):
        self.bp = Blueprint("auth", __name__)
        self.controller = AuthController()
        self.access = AccessControl()

    def register(self):
        self.bp.route("/")(self.controller.home)
        self.bp.route("/login", methods=["GET", "POST"])(self.controller.login)
        self.bp.route("/register", methods=["GET", "POST"])(self.controller.register)
        self.bp.route("/logout")(self.controller.logout)
        self.bp.route("/dashboard")(self.access.login_required(self.controller.dashboard))

        return self.bp
