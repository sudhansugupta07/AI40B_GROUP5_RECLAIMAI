from datetime import datetime, timedelta
from flask import session


class SampleData:
    """TEMPORARY sample data (plain constants) - NO database yet.

    TODO (Sunday): replace these constants with MySQL queries.
    Small UI state (thresholds, decisions, role changes) is kept in the Flask session only.
    """

    TIME_FORMAT = "%Y-%m-%d %H:%M"

    USERS = {
        1: {"id": 1, "name": "Sita Gurung",   "email": "sita@mail.com",   "role": "user",   "failed_verifications": 0},
        2: {"id": 2, "name": "Ram Thapa",     "email": "ram@mail.com",    "role": "finder", "failed_verifications": 0},
        3: {"id": 3, "name": "Maya Shrestha", "email": "maya@mail.com",   "role": "staff",  "failed_verifications": 0},
        4: {"id": 4, "name": "Admin Karki",   "email": "admin@mail.com",  "role": "admin",  "failed_verifications": 0},
        5: {"id": 5, "name": "Bikash Rai",    "email": "bikash@mail.com", "role": "user",   "failed_verifications": 4},
    }

    NEARBY_AREAS = [
        {"durbar", "basantapur", "kathmandu"},
        {"thamel", "chowk"},
        {"ratna", "newroad"},
    ]

    RECOVERY_POINTS = [
        {"id": 1, "name": "Tourist Police Booth - Basantapur", "address": "Basantapur, Kathmandu", "type": "Police",
         "phone": "+977-1-4247041", "lat": 27.7042, "lng": 85.3075, "verified": True},
        {"id": 2, "name": "Thamel Community Help Desk", "address": "Thamel Marg, Kathmandu", "type": "Community",
         "phone": "+977-1-4700001", "lat": 27.7154, "lng": 85.3123, "verified": True},
        {"id": 3, "name": "Patan Campus Security Office", "address": "Lagankhel, Lalitpur", "type": "Campus",
         "phone": "+977-1-5521111", "lat": 27.6683, "lng": 85.3206, "verified": False},
    ]

    # Private attributes are NEVER shown in the public listing or to the finder.
    CLAIMS = {
        "CL-3001": {"id": "CL-3001", "user_id": 1, "item": "Black Samsung Galaxy phone", "reference": "LR-1001",
                    "private": {"lock_screen_wallpaper": "mountain", "case_colour": "blue",
                                "sticker_on_back": "cat", "last_four_imei": "4821"}},
        "CL-3002": {"id": "CL-3002", "user_id": 1, "item": "Red backpack", "reference": "LR-1003",
                    "private": {"keychain": "elephant", "inside_pocket_item": "umbrella", "brand_tag": "wildcraft"}},
    }

    QUESTION_TEXT = {
        "lock_screen_wallpaper": "What is on the phone's lock-screen wallpaper?",
        "case_colour": "What colour is the phone case?",
        "sticker_on_back": "What sticker is on the back of the item?",
        "last_four_imei": "What are the last four digits of the IMEI?",
        "keychain": "What keychain is attached to the bag?",
        "inside_pocket_item": "Name one item kept in the inner pocket.",
        "brand_tag": "What brand tag is inside the item?",
    }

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
            {"id": "LR-1004", "type": "lost", "user_id": 5, "category": "Other",
             "description": "Free iPhone giveaway click link",
             "location": "Online", "when": cls._ago(days=1)},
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

    @classmethod
    def match_samples(cls):
        """Potential matches used by the alert centre (user 1)."""
        return [
            {"id": 1, "user_id": 1, "lost": "LR-1001", "found": "FR-2001", "score": 91,
             "item": "Black Samsung phone", "created": cls._ago(hours=5)},
            {"id": 2, "user_id": 1, "lost": "LR-1003", "found": "FR-2003", "score": 58,
             "item": "Red backpack", "created": cls._ago(hours=30)},
            {"id": 3, "user_id": 1, "lost": "LR-1001", "found": "FR-2009", "score": 74,
             "item": "Phone with blue case", "created": cls._ago(days=2)},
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