from flask import render_template


class ReportLostController:

    def index(self):
        return render_template("report_lost.html")