from app.controllers.finder_check import finder_check
from flask import Blueprint
from app.controllers.claims_controller import ClaimsController
from app.controllers.roles_controller import AccessControl


class ClaimsRoutes:

    def __init__(self):
        self.bp = Blueprint("claims", __name__)
        self.controller = ClaimsController()
        self.access = AccessControl()

    def register(self):
        reviewers = self.access.role_required("staff", "admin")

        self.bp.route("/claims")(self.access.login_required(self.controller.mine))
        self.bp.route("/claims/<int:claim_id>/finder", methods=["GET", "POST"])(self.access.login_required(finder_check))
        self.bp.route("/claims/review")(reviewers(self.controller.review))
        self.bp.route("/claims/<int:claim_id>/advance", methods=["POST"])(reviewers(self.controller.advance))

        return self.bp