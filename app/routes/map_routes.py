from flask import Blueprint
from app.controllers.map_controller import MapController
from app.controllers.roles_controller import AccessControl


class MapRoutes:

    def __init__(self):
        self.bp = Blueprint("map", __name__)
        self.controller = MapController()
        self.access = AccessControl()

    def register(self):
        login = self.access.login_required

        self.bp.route("/map")(login(self.controller.index))
        self.bp.route("/api/map-data")(login(self.controller.data))

        return self.bp