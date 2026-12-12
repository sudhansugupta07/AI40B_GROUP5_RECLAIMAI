from app.database import Database
from app.models.base_model import BaseModel


class DuplicateModel(BaseModel):
    table = "duplicate_decisions"
    columns = ("pair_key", "report_a", "report_b", "status", "decided_by")

    @classmethod
    def decisions(cls):
        return {row["pair_key"]: row["status"] for row in Database.fetch_all("SELECT pair_key, status FROM duplicate_decisions")}

    @classmethod
    def save(cls, pair_key, report_a, report_b, status, user_id):
        Database.execute(
            "INSERT INTO duplicate_decisions (pair_key, report_a, report_b, status, decided_by) VALUES (%s,%s,%s,%s,%s) "
            "ON DUPLICATE KEY UPDATE status = VALUES(status), decided_by = VALUES(decided_by)",
            (pair_key, report_a, report_b, status, user_id))

    @classmethod
    def merged_secondaries(cls):
        """Reports merged into another one: they must not send a second notification."""
        return {row["report_b"] for row in Database.fetch_all(
            "SELECT report_b FROM duplicate_decisions WHERE status = 'merged'")}