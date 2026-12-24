from flask import Blueprint
from app.controllers.recovery_controller import RecoveryController
from app.controllers.roles_controller import AccessControl


class RecoveryRoutes:

    def __init__(self):
        self.bp = Blueprint("recovery", __name__)
        self.controller = RecoveryController()
        self.access = AccessControl()

    def register(self):
        login = self.access.login_required
        staff = self.access.role_required("staff", "admin")

        self.bp.route("/recovery")(login(self.controller.index))
        self.bp.route("/recovery/<int:case_id>/message", methods=["POST"])(login(self.controller.send_message))
        self.bp.route("/recovery/<int:case_id>/book", methods=["POST"])(login(self.controller.book))
        self.bp.route("/recovery/<int:case_id>/report", methods=["POST"])(login(self.controller.report_chat))
        self.bp.route("/recovery/<int:case_id>/confirm", methods=["POST"])(staff(self.controller.confirm_handover))

        return self.bp
