from flask import render_template


class ReportFoundController:

    def index(self):
        return render_template("report_found.html")