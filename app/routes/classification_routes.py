from flask import Blueprint
from app.controllers.classification_controller import ClassificationController


class ClassificationRoutes:

    def __init__(self):
        self.bp = Blueprint("classification", __name__)
        self.controller = ClassificationController()

    def register(self):
        self.bp.route("/classify")(self.controller.index)
        self.bp.route("/api/classify")(self.controller.suggest_api)
        self.bp.route("/classify/submit", methods=["POST"])(self.controller.submit)
        self.bp.route("/classify/confirmation/<reference>")(self.controller.confirmation)

        return self.bp
    