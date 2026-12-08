from flask import Blueprint
from app.controllers import attribute_extraction_controller as c
from app.controllers.roles_controller import login_required


class AttributeExtractionRoutes:
    def register(self):
        bp = Blueprint("attributes", __name__)
        bp.add_url_rule("/attributes", "index", login_required(c.index))
        bp.add_url_rule("/attributes/analyse", "analyse", login_required(c.analyse), methods=["POST"])
        bp.add_url_rule("/attributes/confirm", "confirm", login_required(c.confirm), methods=["POST"])
        return bp
    