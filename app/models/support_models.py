from app.database import Database
from app.models.base_model import BaseModel


class GeocodeCacheModel(BaseModel):
    table = "geocode_cache"
    primary_key = "query"
    columns = ("lat", "lng", "found")

    @classmethod
    def get(cls, query):
        return Database.fetch_one("SELECT lat, lng, found FROM geocode_cache WHERE query = %s", (query,))

    @classmethod
    def put(cls, query, lat, lng):
        Database.execute(
            "INSERT INTO geocode_cache (query, lat, lng, found) VALUES (%s,%s,%s,%s) "
            "ON DUPLICATE KEY UPDATE lat = VALUES(lat), lng = VALUES(lng), found = VALUES(found)",
            (query[:255], lat, lng, 0 if lat is None else 1))


class SynonymModel(BaseModel):
    table = "synonym_cache"
    primary_key = "word"
    columns = ("synonyms",)

    @classmethod
    def all_words(cls):
        return {row["word"]: {w for w in row["synonyms"].split(",") if w}
                for row in Database.fetch_all("SELECT word, synonyms FROM synonym_cache")}

    @classmethod
    def put(cls, word, synonyms):
        Database.execute("INSERT INTO synonym_cache (word, synonyms) VALUES (%s,%s) "
                         "ON DUPLICATE KEY UPDATE synonyms = VALUES(synonyms)", (word, ",".join(sorted(synonyms))[:500]))


class StatusUpdateModel(BaseModel):
    table = "status_updates"
    columns = ("user_id", "title", "body", "link", "is_read")

    @classmethod
    def notify(cls, user_id, title, body, link=None):
        cls.create(user_id=user_id, title=title[:150], body=body[:300], link=link)

    @classmethod
    def for_user(cls, user_id, limit=50):
        return Database.fetch_all("SELECT * FROM status_updates WHERE user_id = %s ORDER BY id DESC LIMIT %s", (user_id, limit))

    @classmethod
    def unread_count(cls, user_id):
        return Database.fetch_one("SELECT COUNT(*) AS n FROM status_updates WHERE user_id = %s AND is_read = 0", (user_id,))["n"]

    @classmethod
    def mark_read(cls, user_id, update_id):
        Database.execute("UPDATE status_updates SET is_read = 1 WHERE id = %s AND user_id = %s", (update_id, user_id))

    @classmethod
    def mark_all(cls, user_id):
        Database.execute("UPDATE status_updates SET is_read = 1 WHERE user_id = %s", (user_id,))


class ChatReportModel(BaseModel):
    table = "chat_reports"
    columns = ("case_id", "reporter_id", "reason", "status")

    @classmethod
    def open_and_recent(cls, limit=50):
        return Database.fetch_all(
            "SELECT r.id, r.case_id, r.reason, r.status, r.created_at, COALESCE(u.name, 'Unknown') AS reporter "
            "FROM chat_reports r LEFT JOIN users u ON u.id = r.reporter_id ORDER BY r.status = 'reviewed', r.id DESC LIMIT %s", (limit,))


class DismissalModel(BaseModel):
    table = "match_dismissals"
    columns = ("user_id", "lost_report_id", "found_report_id")

    @classmethod
    def dismiss(cls, user_id, lost_id, found_id):
        Database.execute("INSERT IGNORE INTO match_dismissals (user_id, lost_report_id, found_report_id) VALUES (%s,%s,%s)",
                         (user_id, lost_id, found_id))

    @classmethod
    def for_user(cls, user_id):
        return {(r["lost_report_id"], r["found_report_id"]) for r in Database.fetch_all(
            "SELECT lost_report_id, found_report_id FROM match_dismissals WHERE user_id = %s", (user_id,))}
