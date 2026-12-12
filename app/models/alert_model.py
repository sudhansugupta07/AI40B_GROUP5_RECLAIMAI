from app.database import Database
from app.models.base_model import BaseModel


class AlertSettingsModel(BaseModel):
    table = "alert_settings"
    primary_key = "user_id"
    columns = ("threshold", "email_alerts")
    DEFAULTS = {"threshold": 60, "email": False}

    @classmethod
    def for_user(cls, user_id):
        row = Database.fetch_one("SELECT threshold, email_alerts FROM alert_settings WHERE user_id = %s", (user_id,))
        return {"threshold": row["threshold"], "email": bool(row["email_alerts"])} if row else dict(cls.DEFAULTS)

    @classmethod
    def save(cls, user_id, threshold, email):
        Database.execute(
            "INSERT INTO alert_settings (user_id, threshold, email_alerts) VALUES (%s,%s,%s) "
            "ON DUPLICATE KEY UPDATE threshold = VALUES(threshold), email_alerts = VALUES(email_alerts)",
            (user_id, threshold, 1 if email else 0))


class MatchAlertModel(BaseModel):
    table = "match_alerts"
    columns = ("user_id", "lost_report_id", "found_report_id", "score", "is_read")

    @classmethod
    def upsert(cls, user_id, lost_id, found_id, score):
        Database.execute(
            "INSERT INTO match_alerts (user_id, lost_report_id, found_report_id, score) VALUES (%s,%s,%s,%s) "
            "ON DUPLICATE KEY UPDATE score = VALUES(score)", (user_id, lost_id, found_id, score))

    @classmethod
    def for_user(cls, user_id, threshold):
        return Database.fetch_all(
            "SELECT a.id, a.score, a.is_read, a.created_at, a.lost_report_id, a.found_report_id, "
            "f.category, f.description AS found_description "
            "FROM match_alerts a "
            "JOIN found_reports f ON f.id = a.found_report_id AND f.removed = 0 "
            "JOIN lost_reports l ON l.id = a.lost_report_id AND l.removed = 0 "
            "WHERE a.user_id = %s AND a.score >= %s ORDER BY a.created_at DESC, a.id DESC", (user_id, threshold))

    @classmethod
    def unread_count(cls, user_id, threshold):
        return Database.fetch_one(
            "SELECT COUNT(*) AS n FROM match_alerts a "
            "JOIN found_reports f ON f.id = a.found_report_id AND f.removed = 0 "
            "JOIN lost_reports l ON l.id = a.lost_report_id AND l.removed = 0 "
            "WHERE a.user_id = %s AND a.score >= %s AND a.is_read = 0", (user_id, threshold))["n"]

    @classmethod
    def mark_read(cls, user_id, alert_id):
        Database.execute("UPDATE match_alerts SET is_read = 1 WHERE id = %s AND user_id = %s", (alert_id, user_id))

    @classmethod
    def mark_all(cls, user_id, threshold):
        Database.execute("UPDATE match_alerts SET is_read = 1 WHERE user_id = %s AND score >= %s", (user_id, threshold))

    @classmethod
    def delete_for_lost(cls, lost_id):
        Database.execute("DELETE FROM match_alerts WHERE lost_report_id = %s", (lost_id,))