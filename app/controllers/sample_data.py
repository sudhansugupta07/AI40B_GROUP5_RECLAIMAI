from flask import session


class SampleData:
    """Small shared helpers. (The old fake users, reports and claims were removed: everything now lives in MySQL.)"""

    TIME_FORMAT = "%Y-%m-%d %H:%M"

    @staticmethod
    def get_state(key, default):
        """A per-user screen preference kept in the browser session (for example the match threshold)."""
        return session.get(key, default)

    @staticmethod
    def set_state(key, value):
        session[key] = value