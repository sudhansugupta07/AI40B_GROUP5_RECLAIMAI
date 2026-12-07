from flask import Blueprint
from app.controllers.upload_controller import UploadController


class UploadRoutes:

    def __init__(self):
        self.bp = Blueprint("upload", __name__)
        self.controller = UploadController()

    def register(self):
        self.bp.route("/upload")(self.controller.index)
        self.bp.route("/upload/add", methods=["POST"])(self.controller.upload)
        self.bp.route("/upload/<image_id>/delete", methods=["POST"])(self.controller.delete)
        self.bp.route("/upload/<image_id>/replace", methods=["POST"])(self.controller.replace)
        self.bp.route("/upload/complete", methods=["POST"])(self.controller.complete)

        return self.bp