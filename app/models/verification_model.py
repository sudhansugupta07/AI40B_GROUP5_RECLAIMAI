from app.database import Database
from app.models.base_model import BaseModel


class VerificationModel(BaseModel):
    table = "verification_results"
    primary_key = "claim_id"
    columns = ("status", "confidence", "attempts")

    CLAIM_SQL = ("SELECT cl.id, cl.user_id, cl.status AS claim_status, cl.stage, cl.lost_report_id, cl.found_report_id, "
                 "f.category, f.description FROM ownership_claims cl "
                 "JOIN found_reports f ON f.id = cl.found_report_id ")

    @classmethod
    def claims_for_user(cls, user_id):
        return Database.fetch_all(cls.CLAIM_SQL + "WHERE cl.user_id = %s ORDER BY cl.id DESC", (user_id,))

    @classmethod
    def claim_for_user(cls, claim_id, user_id):
        return Database.fetch_one(cls.CLAIM_SQL + "WHERE cl.id = %s AND cl.user_id = %s", (claim_id, user_id))

    @classmethod
    def result(cls, claim_id):
        return Database.fetch_one("SELECT status, confidence, attempts FROM verification_results WHERE claim_id = %s", (claim_id,))

    @classmethod
    def save_result(cls, claim_id, status, confidence, attempts):
        Database.execute(
            "INSERT INTO verification_results (claim_id, status, confidence, attempts) VALUES (%s,%s,%s,%s) "
            "ON DUPLICATE KEY UPDATE status = VALUES(status), confidence = VALUES(confidence), attempts = VALUES(attempts)",
            (claim_id, status, confidence, attempts))