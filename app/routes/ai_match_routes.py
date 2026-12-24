from flask import Blueprint
from app.controllers.ai_match_controller import AiMatchController


class AiMatchRoutes:

    def __init__(self):
        self.bp = Blueprint("ai_match", __name__)
        self.controller = AiMatchController()

    def register(self):
        self.bp.route("/matches")(self.controller.index)
        self.bp.route("/matches/dismiss", methods=["POST"])(self.controller.dismiss)

        return self.bp