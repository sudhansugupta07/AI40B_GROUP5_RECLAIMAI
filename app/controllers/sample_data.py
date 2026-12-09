from datetime import datetime, timedelta
from flask import session


class SampleData:
    """TEMPORARY sample data (plain constants) - NO database yet.

    TODO (Sunday): replace these constants with MySQL queries.
    Small UI state (thresholds, role changes) is kept in the Flask session only.
    """

    TIME_FORMAT = "%Y-%m-%d %H:%M"

    USERS = {
        1: {"id": 1, "name": "Sita Gurung",   "email": "sita@mail.com",   "role": "user"},
        2: {"id": 2, "name": "Ram Thapa",     "email": "ram@mail.com",    "role": "finder"},
        3: {"id": 3, "name": "Maya Shrestha", "email": "maya@mail.com",   "role": "staff"},
        4: {"id": 4, "name": "Admin Karki",   "email": "admin@mail.com",  "role": "admin"},
        5: {"id": 5, "name": "Bikash Rai",    "email": "bikash@mail.com", "role": "user"},
    }

    NEARBY_AREAS = [
        {"durbar", "basantapur", "kathmandu"},
        {"thamel", "chowk"},
        {"ratna", "newroad"},
    ]

    # ---------- helpers ----------

    @classmethod
    def _ago(cls, **delta):
        return (datetime.now() - timedelta(**delta)).strftime(cls.TIME_FORMAT)

    @classmethod
    def reports(cls):
        """Sample lost and found reports. Times are relative to 'now'."""
        return [
            {"id": "LR-1001", "type": "lost", "user_id": 1, "category": "Phone",
             "description": "Black Samsung Galaxy phone with blue case",
             "location": "Kathmandu Durbar Square", "when": cls._ago(days=2)},
            {"id": "LR-1002", "type": "lost", "user_id": 5, "category": "Phone",
             "description": "Black Samsung Galaxy phone, blue cover",
             "location": "Durbar Square, Kathmandu", "when": cls._ago(days=2, hours=3)},
            {"id": "LR-1003", "type": "lost", "user_id": 1, "category": "Bag",
             "description": "Red backpack with laptop sleeve",
             "location": "Thamel", "when": cls._ago(days=4)},
            {"id": "FR-2001", "type": "found", "user_id": 2, "category": "Phone",
             "description": "Black Samsung phone with blue case found on bench",
             "location": "Basantapur", "when": cls._ago(days=1)},
            {"id": "FR-2002", "type": "found", "user_id": 2, "category": "Documents",
             "description": "Citizenship card in brown wallet",
             "location": "Ratna Park", "when": cls._ago(days=3)},
            {"id": "FR-2003", "type": "found", "user_id": 2, "category": "Bag",
             "description": "Red backpack, laptop compartment inside",
             "location": "Thamel Chowk", "when": cls._ago(days=3, hours=6)},
        ]

    # ---------- session state (UI only, not a database) ----------

    @staticmethod
    def get_state(key, default):
        return session.get(key, default)

    @staticmethod
    def set_state(key, value):
        session[key] = value

    @classmethod
    def log_action(cls, actor_id, action, target):
        log = list(session.get("audit_log", []))
        log.insert(0, {
            "admin_id": actor_id,
            "admin": cls.USERS.get(actor_id, {}).get("name", "System"),
            "action": action,
            "target": target,
            "at": datetime.now().strftime(cls.TIME_FORMAT),
        })
        session["audit_log"] = log[:30]