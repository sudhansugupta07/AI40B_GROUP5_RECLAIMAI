from flask import Blueprint
from app.controllers.verification_controller import VerificationController
from app.controllers.roles_controller import AccessControl


class VerificationRoutes:

    def __init__(self):
        self.bp = Blueprint("verification", __name__)
        self.controller = VerificationController()
        self.access = AccessControl()

    def register(self):
        owner_only = self.access.role_required("user", "admin")

        self.bp.route("/verification")(owner_only(self.controller.index))
        self.bp.route("/verification/<claim_id>")(owner_only(self.controller.start))
        self.bp.route("/verification/<claim_id>/submit", methods=["POST"])(owner_only(self.controller.submit))

        return self.bp
