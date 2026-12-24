from flask import render_template
from app.controllers.roles_controller import AccessControl
from app.controllers.status_service import StatusService


class StatusController:
    """Story 24: where each of my reports stands, with its full timeline."""

    def __init__(self):
        self.access = AccessControl()

    def index(self):
        return render_template("status.html", items=StatusService.for_user(self.access.current_user_id()))
