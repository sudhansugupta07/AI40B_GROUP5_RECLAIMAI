from flask import Blueprint
from app.controllers.recovery_points_controller import RecoveryPointsController
from app.controllers.roles_controller import AccessControl


class RecoveryPointsRoutes:

    def __init__(self):
        self.bp = Blueprint("recovery_points", __name__)
        self.controller = RecoveryPointsController()
        self.access = AccessControl()

    def register(self):
        login_required = self.access.login_required
        admin_only = self.access.role_required("admin")
        can_book = self.access.role_required("user", "finder", "admin")
        can_confirm = self.access.role_required("staff", "admin")

        self.bp.route("/recovery-points")(login_required(self.controller.index))
        self.bp.route("/recovery-points/add", methods=["POST"])(admin_only(self.controller.add_point))
        self.bp.route("/recovery-points/<int:point_id>/verify", methods=["POST"])(admin_only(self.controller.toggle_verify))
        self.bp.route("/recovery-points/handover", methods=["POST"])(can_book(self.controller.schedule_handover))
        self.bp.route("/recovery-points/handover/<int:handover_id>/confirm", methods=["POST"])(can_confirm(self.controller.confirm_handover))

        return self.bp