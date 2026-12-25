from functools import wraps
from flask import render_template, request, redirect, url_for, session, current_app, abort, flash
from werkzeug.routing import BuildError
from app.models.audit_log_model import AuditLogModel
from app.models.user_model import UserModel


class AccessControl:
    """Role helpers and decorators shared by the new routes (Sprint 2 - Story 1.2)."""

    ROLES = ("user", "finder", "staff", "admin")

    # ---------- helpers ----------

    @staticmethod
    def is_logged_in():
        return bool(session.get("user_id"))          # a real logged-in session is always required

    @classmethod
    def current_role(cls):
        role = session.get("role")
        if not role and isinstance(session.get("user"), dict):
            role = session["user"].get("role")
        if role == "finder":
            return "user"          # every normal account can report lost AND found
        return role if role in cls.ROLES else "user"

    @staticmethod
    def current_user_id():
        user_id = session.get("user_id")
        if user_id is None and isinstance(session.get("user"), dict):
            user_id = session["user"].get("id")
        return user_id or 1

    @staticmethod
    def _login_url():
        for endpoint in ("auth.login", "login"):
            try:
                return url_for(endpoint, next=request.path)
            except BuildError:
                continue
        return "/"

    @classmethod
    def refresh_session_role(cls, user_id):
        """Call after a successful login so role changes apply on the next login."""
        user = UserModel.find(user_id)
        if user:
            session["role"] = user["role"]
            session["user_id"] = user_id

    # ---------- decorators ----------

    @classmethod
    def login_required(cls, view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if not cls.is_logged_in():
                return redirect(cls._login_url())
            return view(*args, **kwargs)
        return wrapper

    @classmethod
    def role_required(cls, *roles):
        def decorator(view):
            @wraps(view)
            def wrapper(*args, **kwargs):
                if not cls.is_logged_in():
                    return redirect(cls._login_url())
                if cls.current_role() not in (roles + ("user",) if "finder" in roles else roles):
                    abort(403)
                return view(*args, **kwargs)
            return wrapper
        return decorator


class RolesController:

    ACCESS_MATRIX = [
        ("Report lost item", ("user",)),
        ("Report found item", ("finder",)),
        ("Submit and verify ownership claim", ("user",)),
        ("Review claims / confirm handover", ("staff", "admin")),
        ("Register recovery points", ("admin",)),
        ("Moderation and suspensions", ("admin",)),
        ("Assign user roles", ("admin",)),
    ]

    def __init__(self):
        self.access = AccessControl()

    # ---------- actions ----------

    def roles_page(self):
        return render_template(
            "roles.html",
            users=UserModel.all_users(),
            roles=self.access.ROLES,
            matrix=self.ACCESS_MATRIX,
            role=self.access.current_role(),
            demo=current_app.config.get("RC_DEMO_MODE"),
        )

    def assign_role(self, user_id):
        new_role = request.form.get("role")
        user = UserModel.find(user_id)
        if new_role not in self.access.ROLES or not user:
            abort(400)
        if user_id == self.access.current_user_id():
            flash("You cannot change your own role.", "error")
            return redirect(url_for("roles.roles_page"))

        UserModel.set_role(user_id, new_role)          # one primary role per account
        AuditLogModel.log(self.access.current_user_id(), f"Changed role to {new_role}", user["name"])
        flash(f"{user['name']} is now '{new_role}'. It applies on their next page load.")
        return redirect(url_for("roles.roles_page"))

    def switch_role(self, role):
        """Demo preview of each menu. Switched off when RC_DEMO_MODE is False."""
        if not current_app.config.get("RC_DEMO_MODE") or role not in self.access.ROLES:
            abort(404)
        session["role"] = role
        session["user_id"] = next(u["id"] for u in UserModel.all_users() if u["role"] == role)
        return redirect(request.referrer or url_for("auth.dashboard"))

    def forbidden(self, error):
        return render_template("errors/403.html", role=self.access.current_role()), 403

from functools import wraps
from flask import render_template, request, redirect, url_for, session, current_app, abort, flash
from werkzeug.routing import BuildError
from app.models.audit_log_model import AuditLogModel
from app.models.user_model import UserModel


class AccessControl:
    """Role helpers and decorators shared by the new routes (Sprint 2 - Story 1.2)."""

    ROLES = ("user", "finder", "staff", "admin")

    # ---------- helpers ----------

    @staticmethod
    def is_logged_in():
        return bool(session.get("user_id"))          # a real logged-in session is always required

    @classmethod
    def current_role(cls):
        role = session.get("role")
        if not role and isinstance(session.get("user"), dict):
            role = session["user"].get("role")
        if role == "finder":
            return "user"          # every normal account can report lost AND found
        return role if role in cls.ROLES else "user"

    @staticmethod
    def current_user_id():
        user_id = session.get("user_id")
        if user_id is None and isinstance(session.get("user"), dict):
            user_id = session["user"].get("id")
        return user_id or 1

    @staticmethod
    def _login_url():
        for endpoint in ("auth.login", "login"):
            try:
                return url_for(endpoint, next=request.path)
            except BuildError:
                continue
        return "/"

    @classmethod
    def refresh_session_role(cls, user_id):
        """Call after a successful login so role changes apply on the next login."""
        user = UserModel.find(user_id)
        if user:
            session["role"] = user["role"]
            session["user_id"] = user_id

    # ---------- decorators ----------

    @classmethod
    def login_required(cls, view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if not cls.is_logged_in():
                return redirect(cls._login_url())
            return view(*args, **kwargs)
        return wrapper

    @classmethod
    def role_required(cls, *roles):
        def decorator(view):
            @wraps(view)
            def wrapper(*args, **kwargs):
                if not cls.is_logged_in():
                    return redirect(cls._login_url())
                if cls.current_role() not in (roles + ("user",) if "finder" in roles else roles):
                    abort(403)
                return view(*args, **kwargs)
            return wrapper
        return decorator


class RolesController:

    ACCESS_MATRIX = [
        ("Report lost item", ("user",)),
        ("Report found item", ("finder",)),
        ("Submit and verify ownership claim", ("user",)),
        ("Review claims / confirm handover", ("staff", "admin")),
        ("Register recovery points", ("admin",)),
        ("Moderation and suspensions", ("admin",)),
        ("Assign user roles", ("admin",)),
    ]

    def __init__(self):
        self.access = AccessControl()

    # ---------- actions ----------

    def roles_page(self):
        return render_template(
            "roles.html",
            users=UserModel.all_users(),
            roles=self.access.ROLES,
            matrix=self.ACCESS_MATRIX,
            role=self.access.current_role(),
            demo=current_app.config.get("RC_DEMO_MODE"),
        )

    def assign_role(self, user_id):
        new_role = request.form.get("role")
        user = UserModel.find(user_id)
        if new_role not in self.access.ROLES or not user:
            abort(400)
        if user_id == self.access.current_user_id():
            flash("You cannot change your own role.", "error")
            return redirect(url_for("roles.roles_page"))

        UserModel.set_role(user_id, new_role)          # one primary role per account
        AuditLogModel.log(self.access.current_user_id(), f"Changed role to {new_role}", user["name"])
        flash(f"{user['name']} is now '{new_role}'. It applies on their next page load.")
        return redirect(url_for("roles.roles_page"))

    def switch_role(self, role):
        """Demo preview of each menu. Switched off when RC_DEMO_MODE is False."""
        if not current_app.config.get("RC_DEMO_MODE") or role not in self.access.ROLES:
            abort(404)
        session["role"] = role
        session["user_id"] = next(u["id"] for u in UserModel.all_users() if u["role"] == role)
        return redirect(request.referrer or url_for("auth.dashboard"))

    def forbidden(self, error):
        return render_template("errors/403.html", role=self.access.current_role()), 403