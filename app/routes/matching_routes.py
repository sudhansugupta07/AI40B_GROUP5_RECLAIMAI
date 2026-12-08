from flask import Blueprint
from app.controllers import matching_controller as c
from app.controllers.roles_controller import login_required


class MatchingRoutes:
    def register(self):
        bp = Blueprint("matching", __name__)
        bp.add_url_rule("/matching", "index", login_required(c.index))
        bp.add_url_rule("/matching/rematch", "rematch", login_required(c.rematch), methods=["POST"])
        return bp