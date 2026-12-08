"""TEMPORARY sample data (plain constants) - NO database. Replace with MySQL queries later.
Week 2 version. Small UI state is kept in the Flask session only."""
from datetime import datetime, timedelta
from flask import session

_now = datetime.now()
_fmt = lambda d: d.strftime("%Y-%m-%d %H:%M")

USERS = {
    1: {"id": 1, "name": "Sita Gurung",   "email": "sita@mail.com",   "role": "user",   "failed_verifications": 0},
    2: {"id": 2, "name": "Ram Thapa",     "email": "ram@mail.com",    "role": "finder", "failed_verifications": 0},
    3: {"id": 3, "name": "Maya Shrestha", "email": "maya@mail.com",   "role": "staff",  "failed_verifications": 0},
    4: {"id": 4, "name": "Admin Karki",   "email": "admin@mail.com",  "role": "admin",  "failed_verifications": 0},
    5: {"id": 5, "name": "Bikash Rai",    "email": "bikash@mail.com", "role": "user",   "failed_verifications": 4},
}

REPORTS = [
    {"id": "LR-1001", "type": "lost",  "user_id": 1, "category": "Phone", "description": "Black Samsung Galaxy phone with blue case",
     "location": "Kathmandu Durbar Square", "when": _fmt(_now - timedelta(days=2))},
    {"id": "LR-1002", "type": "lost",  "user_id": 5, "category": "Phone", "description": "Black Samsung Galaxy phone, blue cover",
     "location": "Durbar Square, Kathmandu", "when": _fmt(_now - timedelta(days=2, hours=3))},
    {"id": "LR-1003", "type": "lost",  "user_id": 1, "category": "Bag", "description": "Red backpack with laptop sleeve",
     "location": "Thamel", "when": _fmt(_now - timedelta(days=4))},
    {"id": "FR-2001", "type": "found", "user_id": 2, "category": "Phone", "description": "Black Samsung phone with blue case found on bench",
     "location": "Basantapur", "when": _fmt(_now - timedelta(days=1))},
    {"id": "FR-2002", "type": "found", "user_id": 2, "category": "Documents", "description": "Citizenship card in brown wallet",
     "location": "Ratna Park", "when": _fmt(_now - timedelta(days=3))},
    {"id": "FR-2003", "type": "found", "user_id": 2, "category": "Bag", "description": "Red backpack, laptop compartment inside",
     "location": "Thamel Chowk", "when": _fmt(_now - timedelta(days=3, hours=6))},
]

NEARBY_AREAS = [{"durbar", "basantapur", "kathmandu"}, {"thamel", "chowk"}, {"ratna", "newroad"}]


# ---- tiny session helpers (UI state only, not a database) ----
def get_state(key, default):
    return session.get(key, default)


def set_state(key, value):
    session[key] = value


def log_action(actor_id, action, target):
    log = list(session.get("audit_log", []))
    log.insert(0, {"admin_id": actor_id, "admin": USERS.get(actor_id, {}).get("name", "System"),
                   "action": action, "target": target, "at": _fmt(datetime.now())})
    session["audit_log"] = log[:30]
