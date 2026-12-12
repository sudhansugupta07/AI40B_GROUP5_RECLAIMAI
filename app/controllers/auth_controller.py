import re
from urllib.parse import urlparse
from flask import render_template, redirect, url_for, request, session, flash
from app.models.alert_model import AlertSettingsModel
from app.models.dashboard_model import DashboardModel
from app.models.user_model import UserModel


class AuthController:

    def home(self):
        return redirect(url_for("auth.login"))

    # ---------- login / register / logout ----------

    def login(self):
        if request.method == "POST":
            identifier = request.form.get("email", "").strip()
            password = request.form.get("password", "")
            wants_admin = request.form.get("role") == "admin"

            looks_like_phone = re.fullmatch(r"[+\d\s\-()]{7,}", identifier) is not None
            if identifier and "@" not in identifier and not looks_like_phone:
                return render_template("login.html", identifier=identifier,
                                       error="Your email is missing the '@' symbol."), 400

            user = UserModel.authenticate(identifier, password) if identifier and password else None
            if not user:
                return render_template("login.html", identifier=identifier,
                                       error="Invalid email/phone or password."), 401
            if user["status"] == "suspended":
                return render_template("login.html", identifier=identifier,
                                       error="This account is suspended. Contact an administrator."), 403
            if wants_admin and user["role"] not in ("admin", "staff"):
                return render_template("login.html", identifier=identifier,
                                       error="This account does not have administrator access."), 403

            session.clear()
            session["user_id"] = user["id"]
            session["role"] = user["role"]
            session["name"] = user["name"]
            flash(f"Welcome back, {user['name']}.")

            target = request.args.get("next", "")
            if target.startswith("/") and not urlparse(target).netloc:       # only same-site redirects
                return redirect(target)
            return redirect(url_for("auth.dashboard"))
        return render_template("login.html", identifier="", error=None)

    def register(self):
        form = {key: request.form.get(key, "").strip() for key in ("name", "email", "phone", "role")}
        if request.method == "POST":
            password = request.form.get("password", "")
            error = None
            if not form["name"] or not form["email"] or not password:
                error = "Name, email and password are required."
            elif "@" not in form["email"]:
                error = "Enter a valid email address."
            elif len(password) < 8:
                error = "Password must be at least 8 characters."
            elif UserModel.find_by_email(form["email"]):
                error = "An account with this email already exists."
            elif form["phone"] and UserModel.find_by(phone=form["phone"]):
                error = "That phone number is already registered."
            if error:
                return render_template("register.html", form=form, error=error), 400

            role = form["role"] if form["role"] in ("user", "finder") else "user"      # staff/admin are assigned by an admin
            user_id = UserModel.register(form["name"], form["email"], password, form["phone"], role)

            session.clear()                                   # log the new user straight in
            session["user_id"] = user_id
            session["role"] = role
            session["name"] = form["name"]
            flash(f"Account created. Welcome, {form['name']}!")
            return redirect(url_for("auth.dashboard"))
        return render_template("register.html", form=form, error=None)

    def logout(self):
        session.clear()
        flash("You have been logged out.")
        return redirect(url_for("auth.login"))

    def dashboard(self):
        user_id = session["user_id"]
        stats = DashboardModel.stats(user_id, AlertSettingsModel.for_user(user_id)["threshold"])
        first_name = (session.get("name") or "").split(" ")[0]
        return render_template("dashboard.html", stats=stats, first_name=first_name)
