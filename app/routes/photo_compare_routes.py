from flask import Blueprint
from app.controllers.photo_compare_controller import PhotoCompareController
from app.controllers.roles_controller import AccessControl


class PhotoCompareRoutes:

    def __init__(self):
        self.bp = Blueprint("photo_compare", __name__)
        self.controller = PhotoCompareController()
        self.access = AccessControl()

    def register(self):
        login_required = self.access.login_required

        self.bp.route("/photo-compare", methods=["GET", "POST"])(login_required(self.controller.index))

        return self.bp
    