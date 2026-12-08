from functools import wraps
from flask import render_template, request, redirect, url_for, session, current_app, abort, flash
from app.controllers.sample_data import USERS, log_action, get_state, set_state

ROLES = ("user", "finder", "staff", "admin")
ACCESS_MATRIX = [
    ("Report lost item", ("user",)), ("Report found item", ("finder",)),
    ("Submit & verify ownership claim", ("user",)), ("Review claims / confirm handover", ("staff", "admin")),
    ("Register recovery points", ("admin",)), ("Moderation & suspensions", ("admin",)), ("Assign user roles", ("admin",)),
]


# ---------- helpers & decorators ----------
def is_logged_in():
    if current_app.config.get("RC_DEMO_MODE"):
        return True
    return any(session.get(k) for k in ("user_id", "user", "email", "username"))


def current_role():
    role = session.get("role")
    if not role and isinstance(session.get("user"), dict):
        role = session["user"].get("role")
    return role if role in ROLES else "user"


def current_user_id():
    uid = session.get("user_id")
    if uid is None and isinstance(session.get("user"), dict):
        uid = session["user"].get("id")
    return uid or 1


def _login_url():
    from werkzeug.routing import BuildError
    for ep in ("auth.login", "login"):
        try:
            return url_for(ep, next=request.path)
        except BuildError:
            continue
    return "/"


def login_required(f):
    @wraps(f)
    def wrapper(*a, **kw):
        return f(*a, **kw) if is_logged_in() else redirect(_login_url())
    return wrapper


def role_required(*roles):
    def deco(f):
        @wraps(f)
        def wrapper(*a, **kw):
            if not is_logged_in():
                return redirect(_login_url())
            if current_role() not in roles:
                abort(403)
            return f(*a, **kw)
        return wrapper
    return deco


def refresh_session_role(user_id):
    """Call after a successful login so role changes apply on next login."""
    user = USERS.get(user_id)
    if user:
        session["role"] = get_state("role_overrides", {}).get(str(user_id), user["role"])
        session["user_id"] = user_id


# ---------- views ----------
def roles_page():
    overrides = get_state("role_overrides", {})
    users = [dict(u, role=overrides.get(str(u["id"]), u["role"])) for u in USERS.values()]
    return render_template("roles.html", users=users, roles=ROLES, matrix=ACCESS_MATRIX,
                           role=current_role(), demo=current_app.config.get("RC_DEMO_MODE"))


def assign_role(user_id):
    new_role = request.form.get("role")
    if new_role not in ROLES or user_id not in USERS:
        abort(400)
    overrides = dict(get_state("role_overrides", {}))
    overrides[str(user_id)] = new_role                      # one primary role per account
    set_state("role_overrides", overrides)
    log_action(current_user_id(), f"Changed role to {new_role}", USERS[user_id]["name"])
    flash(f"{USERS[user_id]['name']} is now '{new_role}'. Applies on next login.")
    return redirect(url_for("roles.roles_page"))


def switch_role(role):
    """Demo preview of each menu. Disabled when RC_DEMO_MODE is False."""
    if not current_app.config.get("RC_DEMO_MODE") or role not in ROLES:
        abort(404)
    session["role"] = role
    session["user_id"] = next(u["id"] for u in USERS.values() if u["role"] == role)
    return redirect(request.referrer or "/roles")


def forbidden(_e):
    return render_template("errors/403.html", role=current_role()), 403