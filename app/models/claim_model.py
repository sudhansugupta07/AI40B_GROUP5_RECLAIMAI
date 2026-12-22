from app.database import Database
from app.models.base_model import BaseModel


class ClaimModel(BaseModel):
    table = "ownership_claims"
    columns = ("user_id", "found_report_id", "lost_report_id", "match_score", "verification_confidence", "status",
               "stage", "rejection_reason")

    @classmethod
    def find_for(cls, user_id, found_report_id):
        return cls.find_by(user_id=user_id, found_report_id=found_report_id)

    @classmethod
    def add_answers(cls, claim_id, pairs):
        """Private answers (question, answer). Never shown to the finder."""
        Database.execute_many("INSERT INTO claim_answers (claim_id, question, answer) VALUES (%s,%s,%s)",
                              [(claim_id, question, answer) for question, answer in pairs])

    @classmethod
    def answers(cls, claim_id):
        return Database.fetch_all("SELECT question, answer FROM claim_answers WHERE claim_id = %s ORDER BY id", (claim_id,))

    # ---------- review workflow (stages + history) ----------

    @classmethod
    def log_stage(cls, claim_id, stage, actor_id, note=None):
        Database.execute("INSERT INTO claim_history (claim_id, stage, actor_id, note) VALUES (%s,%s,%s,%s)",
                         (claim_id, stage, actor_id, note))

    @classmethod
    def set_stage(cls, claim_id, stage, actor_id, note=None, reason=None):
        Database.execute("UPDATE ownership_claims SET stage = %s, rejection_reason = %s WHERE id = %s",
                         (stage, reason, claim_id))
        cls.log_stage(claim_id, stage, actor_id, note or reason)

    @classmethod
    def history(cls, claim_id):
        return Database.fetch_all(
            "SELECT h.stage, h.note, h.created_at, COALESCE(u.name, 'System') AS actor, u.role AS actor_role "
            "FROM claim_history h LEFT JOIN users u ON u.id = h.actor_id WHERE h.claim_id = %s ORDER BY h.id", (claim_id,))

    LIST_SQL = ("SELECT cl.id, cl.user_id, u.name AS claimant, cl.stage, cl.status, cl.rejection_reason, cl.match_score, "
                "cl.verification_confidence, cl.created_at, cl.found_report_id, cl.lost_report_id, f.category, "
                "vr.confidence AS check_confidence, vr.attempts AS check_attempts "
                "FROM ownership_claims cl JOIN users u ON u.id = cl.user_id "
                "JOIN found_reports f ON f.id = cl.found_report_id "
                "LEFT JOIN verification_results vr ON vr.claim_id = cl.id ")

    @classmethod
    def for_user(cls, user_id):
        return Database.fetch_all(cls.LIST_SQL + "WHERE cl.user_id = %s ORDER BY cl.id DESC", (user_id,))

    @classmethod
    def review_queue(cls, stage=None):
        if stage:
            return Database.fetch_all(cls.LIST_SQL + "WHERE cl.stage = %s ORDER BY cl.id DESC", (stage,))
        return Database.fetch_all(cls.LIST_SQL + "ORDER BY FIELD(cl.stage, 'Submitted','Under Review','Verification','Approved','Rejected'), cl.id DESC")
