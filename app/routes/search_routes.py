from flask import Blueprint
from app.controllers.search_controller import SearchController


class SearchRoutes:

    def __init__(self):
        self.bp = Blueprint("search", __name__)
        self.controller = SearchController()

    def register(self):
        self.bp.route("/search")(self.controller.index)

        return self.bp