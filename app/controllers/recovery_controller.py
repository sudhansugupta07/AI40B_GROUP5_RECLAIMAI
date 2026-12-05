from flask import render_template


class RecoveryController:

    def index(self):
        return render_template("recovery.html")