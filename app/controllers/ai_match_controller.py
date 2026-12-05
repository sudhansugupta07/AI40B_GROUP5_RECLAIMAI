from flask import render_template


class AiMatchController:

    def index(self):
        return render_template("ai_match.html")