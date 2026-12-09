from flask import Blueprint
from app.controllers.roles_controller import RolesController, AccessControl


class RolesRoutes:

    def __init__(self):
        self.bp = Blueprint("roles", __name__)
        self.controller = RolesController()
        self.access = AccessControl()

    def register(self):
        admin_only = self.access.role_required("admin")

        self.bp.route("/roles")(admin_only(self.controller.roles_page))
        self.bp.route("/roles/<int:user_id>/assign", methods=["POST"])(admin_only(self.controller.assign_role))
        self.bp.route("/switch-role/<role>")(self.controller.switch_role)      # demo only

        return self.bp
