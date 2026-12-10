from flask import Blueprint
from app.controllers.ownership_controller import OwnershipController
from app.controllers.roles_controller import AccessControl


class OwnershipRoutes:

    def __init__(self):
        self.bp = Blueprint("ownership", __name__)
        self.controller = OwnershipController()
        self.access = AccessControl()

    def register(self):
        owners = self.access.role_required("user", "admin")

        self.bp.route("/ownership")(owners(self.controller.index))
        self.bp.route("/ownership/claim", methods=["POST"], endpoint="submit")(owners(self.controller.submit))

        return self.bp
