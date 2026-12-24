from flask import Blueprint
from app.controllers.roles_controller import AccessControl
from app.controllers.search_controller import SearchController


class SearchRoutes:

    def __init__(self):
        self.bp = Blueprint("search", __name__)
        self.controller = SearchController()
        self.access = AccessControl()

    def register(self):
        login = self.access.login_required

        self.bp.route("/search")(login(self.controller.index))
        self.bp.route("/api/search")(login(self.controller.api))

        return self.bp
