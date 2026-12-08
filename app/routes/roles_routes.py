from flask import Blueprint
from app.controllers import roles_controller as c


class RolesRoutes:
    def register(self):
        bp = Blueprint("roles", __name__)
        admin = c.role_required("admin")
        bp.add_url_rule("/roles", "roles_page", admin(c.roles_page))
        bp.add_url_rule("/roles/<int:user_id>/assign", "assign_role", admin(c.assign_role), methods=["POST"])
        bp.add_url_rule("/switch-role/<role>", "switch_role", c.switch_role)       # demo only
        return bp