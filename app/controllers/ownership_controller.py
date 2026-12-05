from flask import render_template


class OwnershipController:

    def index(self):
        return render_template("ownership.html")