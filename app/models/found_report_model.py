from app.database import Database
from app.models.base_model import BaseModel


class FoundReportModel(BaseModel):
    table = "found_reports"
    columns = ("user_id", "category", "found_at", "location", "description", "custody", "recovery_point_id", "status",
               "flagged", "removed", "lat", "lng", "colour", "brand", "category_confidence", "needs_review", "vault_item_id")

    @classmethod
    def open_reports(cls, exclude_user_id=None):
        """Found items still waiting for an owner (never the viewer's own reports)."""
        return Database.fetch_all(
            "SELECT * FROM found_reports WHERE status = 'open' AND removed = 0 AND user_id <> %s ORDER BY found_at DESC",
            (exclude_user_id or 0,))

    @classmethod
    def for_user(cls, user_id):
        return Database.fetch_all("SELECT * FROM found_reports WHERE user_id = %s ORDER BY created_at DESC", (user_id,))

    @classmethod
    def with_point(cls, report_id):
        return Database.fetch_one(
            "SELECT f.*, p.name AS point_name FROM found_reports f "
            "LEFT JOIN recovery_points p ON p.id = f.recovery_point_id WHERE f.id = %s", (report_id,))