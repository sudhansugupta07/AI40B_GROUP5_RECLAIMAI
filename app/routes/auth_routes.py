from flask import Blueprint
from app.controllers.auth_controller import AuthController


class AuthRoutes:

    def __init__(self):
        self.bp = Blueprint("auth", __name__)
        self.controller = AuthController()

    def register(self):
        self.bp.route("/")(self.controller.home)
        self.bp.route("/login", methods=["GET", "POST"])(self.controller.login)
        self.bp.route("/dashboard")(self.controller.dashboard)

        return self.bp