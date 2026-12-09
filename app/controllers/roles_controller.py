from functools import wraps
from flask import render_template, request, redirect, url_for, session, current_app, abort, flash
from werkzeug.routing import BuildError
from app.controllers.sample_data import SampleData


class AccessControl:
    """Role helpers and decorators shared by the new routes (Sprint 2 - Story 1.2)."""

    ROLES = ("user", "finder", "staff", "admin")

    # ---------- helpers ----------

    @staticmethod
    def is_logged_in():
        if current_app.config.get("RC_DEMO_MODE"):
            return True
        return any(session.get(key) for key in ("user_id", "user", "email", "username"))

    @classmethod
    def current_role(cls):
        role = session.get("role")
        if not role and isinstance(session.get("user"), dict):
            role = session["user"].get("role")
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
        user = SampleData.USERS.get(user_id)
        if user:
            overrides = SampleData.get_state("role_overrides", {})
            session["role"] = overrides.get(str(user_id), user["role"])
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
                if cls.current_role() not in roles:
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
        overrides = SampleData.get_state("role_overrides", {})
        users = [dict(u, role=overrides.get(str(u["id"]), u["role"])) for u in SampleData.USERS.values()]
        return render_template(
            "roles.html",
            users=users,
            roles=self.access.ROLES,
            matrix=self.ACCESS_MATRIX,
            role=self.access.current_role(),
            demo=current_app.config.get("RC_DEMO_MODE"),
        )

    def assign_role(self, user_id):
        new_role = request.form.get("role")
        if new_role not in self.access.ROLES or user_id not in SampleData.USERS:
            abort(400)

        # TODO (Sunday): save the new role to the users table in MySQL
        overrides = dict(SampleData.get_state("role_overrides", {}))
        overrides[str(user_id)] = new_role          # one primary role per account
        SampleData.set_state("role_overrides", overrides)

        SampleData.log_action(self.access.current_user_id(), f"Changed role to {new_role}",
                              SampleData.USERS[user_id]["name"])
        flash(f"{SampleData.USERS[user_id]['name']} is now '{new_role}'. Applies on next login.")
        return redirect(url_for("roles.roles_page"))

    def switch_role(self, role):
        """Demo preview of each menu. Switched off when RC_DEMO_MODE is False."""
        if not current_app.config.get("RC_DEMO_MODE") or role not in self.access.ROLES:
            abort(404)
        session["role"] = role
        session["user_id"] = next(u["id"] for u in SampleData.USERS.values() if u["role"] == role)
        return redirect(request.referrer or url_for("auth.dashboard"))

    def forbidden(self, error):
        return render_template("errors/403.html", role=self.access.current_role()), 403
