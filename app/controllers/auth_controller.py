import re
from urllib.parse import urlparse
from flask import render_template, redirect, url_for, request, session, flash
from flask import current_app
from app.controllers.otp_service import OtpService
from app.controllers.status_service import StatusService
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

            role = "user"      # the choice on the form only picks the first page; staff/admin are assigned by an admin
            need_code = current_app.config.get("REQUIRE_EMAIL_VERIFICATION", True)
            user_id = UserModel.register(form["name"], form["email"], password, form["phone"], role, verified=not need_code)

            session.clear()                                   # log the new user straight in
            session["user_id"] = user_id
            session["role"] = role
            session["name"] = form["name"]
            if need_code:
                self._send_code(UserModel.find(user_id), "verify")
                return redirect(url_for("auth.verify_email"))
            flash(f"Account created. Welcome, {form['name']}!")
            return redirect(url_for("classification.index" if form["role"] == "finder" else "report_lost.index"))
        return render_template("register.html", form=form, error=None)

    def logout(self):
        session.clear()
        flash("You have been logged out.")
        return redirect(url_for("auth.login"))

    def dashboard(self):
        user_id = session["user_id"]
        stats = DashboardModel.stats(user_id, AlertSettingsModel.for_user(user_id)["threshold"])
        first_name = (session.get("name") or "").split(" ")[0]
        return render_template("dashboard.html", stats=stats, first_name=first_name, latest=StatusService.latest(user_id))


    # ---------- email / OTP verification (story 1.1) ----------

    @staticmethod
    def _send_code(user, purpose):
        code, emailed = OtpService.issue(user, purpose)
        if emailed:
            flash(f"We emailed a 6-digit code to {user['email']}.")
        elif current_app.config.get("MAIL_DEV_SHOW_CODES", True):
            flash(f"No mail server is set up, so here is your code: {code}")
        else:
            flash("We could not send the email right now. Try again in a minute.", "error")

    def verify_email(self):
        user = UserModel.find(session["user_id"])
        if user["email_verified"]:
            return redirect(url_for("auth.dashboard"))
        if request.method == "POST":
            ok, message = OtpService.check(user["id"], "verify", request.form.get("code", ""))
            if ok:
                UserModel.update(user["id"], email_verified=1)
                flash("Email verified. Your account is active.")
                return redirect(url_for("auth.dashboard"))
            return render_template("verify.html", email=user["email"], error=message), 400
        return render_template("verify.html", email=user["email"], error=None)

    def resend_code(self):
        user = UserModel.find(session["user_id"])
        if not user["email_verified"]:
            self._send_code(user, "verify")
        return redirect(url_for("auth.verify_email"))

    # ---------- forgotten password ----------

    def forgot_password(self):
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            user = UserModel.find_by_email(email) if email else None
            if user:
                self._send_code(user, "reset")
            session["reset_email"] = email
            flash("If that account exists, we sent a code to its email address.")      # same answer either way
            return redirect(url_for("auth.reset_password"))
        return render_template("forgot.html", error=None)

    def reset_password(self):
        email = session.get("reset_email", "")
        if request.method == "POST":
            password, again = request.form.get("password", ""), request.form.get("again", "")
            user = UserModel.find_by_email(email) if email else None
            error = None
            if len(password) < 8:
                error = "Password must be at least 8 characters."
            elif password != again:
                error = "The two passwords do not match."
            elif not user:
                error = "That code is not correct."
            else:
                ok, message = OtpService.check(user["id"], "reset", request.form.get("code", ""))
                if not ok:
                    error = message
            if error:
                return render_template("reset.html", email=email, error=error), 400
            UserModel.set_password(user["id"], password)
            session.pop("reset_email", None)
            flash("Password changed. Please log in.")
            return redirect(url_for("auth.login"))
        if not email:
            return redirect(url_for("auth.forgot_password"))
        return render_template("reset.html", email=email, error=None)

    # ---------- profile (story 1.1) ----------

    def update_profile(self):
        user_id = session["user_id"]
        name, phone = request.form.get("name", "").strip(), request.form.get("phone", "").strip()
        if not name:
            flash("Your name cannot be empty.", "error")
        elif phone and UserModel.phone_taken(phone, user_id):
            flash("That phone number is already used by another account.", "error")
        else:
            UserModel.update(user_id, name=name, phone=phone or None)
            session["name"] = name
            flash("Profile updated.")
        return redirect(url_for("trust.profile"))

    def change_password(self):
        user = UserModel.find(session["user_id"])
        current, new = request.form.get("current", ""), request.form.get("new", "")
        if not UserModel.check_password(user, current):
            flash("Your current password is not correct.", "error")
        elif len(new) < 8:
            flash("The new password must be at least 8 characters.", "error")
        else:
            UserModel.set_password(user["id"], new)
            flash("Password changed.")
        return redirect(url_for("trust.profile"))