from flask import Blueprint
from app.controllers.qr_controller import QrController
from app.controllers.roles_controller import AccessControl


class QrRoutes:

    def __init__(self):
        self.bp = Blueprint("qr", __name__)
        self.controller = QrController()
        self.access = AccessControl()

    def register(self):
        login = self.access.login_required

        self.bp.route("/vault/<int:item_id>/qr/generate", methods=["POST"])(login(self.controller.generate))
        self.bp.route("/vault/<int:item_id>/qr/deactivate", methods=["POST"])(login(self.controller.deactivate))
        self.bp.route("/vault/<int:item_id>/qr.png")(login(self.controller.image))
        self.bp.route("/q/<token>")(self.controller.scan)          # public: the code opens this page

        return self.bp