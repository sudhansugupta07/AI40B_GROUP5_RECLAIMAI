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
        self.bp.route("/verify-email", methods=["GET", "POST"])(self.access.login_required(self.controller.verify_email))
        self.bp.route("/verify-email/resend", methods=["POST"])(self.access.login_required(self.controller.resend_code))
        self.bp.route("/forgot-password", methods=["GET", "POST"])(self.controller.forgot_password)
        self.bp.route("/reset-password", methods=["GET", "POST"])(self.controller.reset_password)
        self.bp.route("/account/update", methods=["POST"])(self.access.login_required(self.controller.update_profile))
        self.bp.route("/account/password", methods=["POST"])(self.access.login_required(self.controller.change_password))
        self.bp.route("/dashboard")(self.access.login_required(self.controller.dashboard))

        return self.bp