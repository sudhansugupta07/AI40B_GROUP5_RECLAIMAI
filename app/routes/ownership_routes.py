from flask import Blueprint
from app.controllers.ownership_controller import OwnershipController


class OwnershipRoutes:

    def __init__(self):
        self.bp = Blueprint("ownership", __name__)
        self.controller = OwnershipController()

    def register(self):
        self.bp.route("/ownership")(self.controller.index)

        return self.bp