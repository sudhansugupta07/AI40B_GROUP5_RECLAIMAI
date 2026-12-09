from flask import Blueprint
from app.controllers.attribute_extraction_controller import AttributeExtractionController
from app.controllers.roles_controller import AccessControl


class AttributeExtractionRoutes:

    def __init__(self):
        self.bp = Blueprint("attributes", __name__)
        self.controller = AttributeExtractionController()
        self.access = AccessControl()

    def register(self):
        login_required = self.access.login_required

        self.bp.route("/attributes")(login_required(self.controller.index))
        self.bp.route("/attributes/analyse", methods=["POST"])(login_required(self.controller.analyse))
        self.bp.route("/attributes/confirm", methods=["POST"])(login_required(self.controller.confirm))

        return self.bp
