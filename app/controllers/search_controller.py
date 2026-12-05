from flask import render_template


class SearchController:

    def index(self):
        return render_template("search.html")