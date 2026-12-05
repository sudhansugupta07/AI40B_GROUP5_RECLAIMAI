from flask import render_template, redirect, url_for, request


class AuthController:

    def home(self):
        return redirect(url_for("auth.login"))

    def login(self):
        if request.method == "POST":
            # TODO (Sunday): check email/password against the database
            return redirect(url_for("auth.dashboard"))
        return render_template("login.html")

    def dashboard(self):
        return render_template("dashboard.html")