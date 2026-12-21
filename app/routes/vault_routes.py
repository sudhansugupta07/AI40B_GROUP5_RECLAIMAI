from flask import Blueprint
from app.controllers.roles_controller import AccessControl
from app.controllers.vault_controller import VaultController


class VaultRoutes:

    def __init__(self):
        self.bp = Blueprint("vault", __name__)
        self.controller = VaultController()
        self.access = AccessControl()

    def register(self):
        login = self.access.login_required

        self.bp.route("/vault")(login(self.controller.index))
        self.bp.route("/vault/add", methods=["POST"])(login(self.controller.add))
        self.bp.route("/vault/<int:item_id>/update", methods=["POST"])(login(self.controller.update))
        self.bp.route("/vault/<int:item_id>/delete", methods=["POST"])(login(self.controller.delete))
        self.bp.route("/vault/<int:item_id>/lost", methods=["POST"], endpoint="to_lost")(login(self.controller.to_lost_report))

        return self.bp