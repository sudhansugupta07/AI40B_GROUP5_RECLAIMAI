from flask import Blueprint
from app.controllers.notification_controller import NotificationController
from app.controllers.roles_controller import AccessControl


class NotificationRoutes:

    def __init__(self):
        self.bp = Blueprint("notifications", __name__)
        self.controller = NotificationController()
        self.access = AccessControl()

    def register(self):
        login_required = self.access.login_required

        self.bp.route("/notifications")(login_required(self.controller.index))
        self.bp.route("/notifications/<int:nid>/read", methods=["POST"])(login_required(self.controller.mark_read))
        self.bp.route("/notifications/updates/<int:uid>/read", methods=["POST"], endpoint="mark_update_read")(login_required(self.controller.mark_update_read))
        self.bp.route("/notifications/read-all", methods=["POST"])(login_required(self.controller.mark_all))
        self.bp.route("/notifications/settings", methods=["POST"])(login_required(self.controller.save_settings))

        return self.bp