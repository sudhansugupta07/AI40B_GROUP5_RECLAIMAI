from flask import Blueprint
from app.controllers.moderation_controller import ModerationController
from app.controllers.roles_controller import AccessControl


class ModerationRoutes:

    def __init__(self):
        self.bp = Blueprint("moderation", __name__)
        self.controller = ModerationController()
        self.access = AccessControl()

    def register(self):
        admin_only = self.access.role_required("admin")

        self.bp.route("/moderation")(admin_only(self.controller.index))
        self.bp.route("/moderation/report/<report_id>/<action>", methods=["POST"])(admin_only(self.controller.report_action))
        self.bp.route("/moderation/account/<int:user_id>/<action>", methods=["POST"])(admin_only(self.controller.account_action))
        self.bp.route("/moderation/chats/<int:report_id>/review", methods=["POST"])(admin_only(self.controller.review_chat))

        return self.bp
    