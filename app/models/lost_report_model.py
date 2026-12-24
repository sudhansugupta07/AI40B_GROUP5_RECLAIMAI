from app.database import Database
from app.models.base_model import BaseModel


class LostReportModel(BaseModel):
    table = "lost_reports"
    columns = ("user_id", "category", "lost_at", "location", "description", "unique_marks", "contact_pref", "status",
               "flagged", "removed", "lat", "lng", "colour", "brand", "category_confidence", "needs_review")

    @classmethod
    def latest_open_for_user(cls, user_id):
        return Database.fetch_one(
            "SELECT * FROM lost_reports WHERE user_id = %s AND status = 'open' AND removed = 0 ORDER BY created_at DESC, id DESC LIMIT 1",
            (user_id,))

    @classmethod
    def for_user(cls, user_id):
        return Database.fetch_all("SELECT * FROM lost_reports WHERE user_id = %s ORDER BY created_at DESC", (user_id,))

    @classmethod
    def open_reports(cls):
        return Database.fetch_all("SELECT * FROM lost_reports WHERE status = 'open' AND removed = 0")