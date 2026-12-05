from flask import Blueprint
from app.controllers.recovery_controller import RecoveryController


class RecoveryRoutes:

    def __init__(self):
        self.bp = Blueprint("recovery", __name__)
        self.controller = RecoveryController()

    def register(self):
        self.bp.route("/recovery")(self.controller.index)

        return self.bp