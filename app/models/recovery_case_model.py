from app.database import Database
from app.models.base_model import BaseModel


class RecoveryCaseModel(BaseModel):
    table = "recovery_cases"
    columns = ("claim_id", "recovery_point_id", "stage", "slot_at")

    DETAIL_SQL = (
        "SELECT rc.*, cl.user_id AS claimant_id, cl.found_report_id, cl.lost_report_id, "
        "f.user_id AS finder_id, f.category, f.description, "
        "p.name AS point_name, p.address AS point_address "
        "FROM recovery_cases rc "
        "JOIN ownership_claims cl ON cl.id = rc.claim_id "
        "JOIN found_reports f ON f.id = cl.found_report_id "
        "LEFT JOIN recovery_points p ON p.id = rc.recovery_point_id "
    )

    @classmethod
    def detail(cls, case_id):
        return Database.fetch_one(cls.DETAIL_SQL + "WHERE rc.id = %s", (case_id,))

    @classmethod
    def latest_for_user(cls, user_id):
        return Database.fetch_one(
            cls.DETAIL_SQL + "WHERE cl.user_id = %s OR f.user_id = %s "
            "ORDER BY COALESCE((SELECT MAX(m.id) FROM chat_messages m WHERE m.case_id = rc.id), 0) DESC, rc.id DESC LIMIT 1",
            (user_id, user_id))
    @classmethod
    def latest_any(cls):
        return Database.fetch_one(cls.DETAIL_SQL + "ORDER BY rc.updated_at DESC, rc.id DESC LIMIT 1")

    @classmethod
    def for_claim(cls, claim_id):
        return cls.find_by(claim_id=claim_id)

    # ---------- chat ----------

    @classmethod
    def messages(cls, case_id):
        return Database.fetch_all("SELECT * FROM chat_messages WHERE case_id = %s ORDER BY id", (case_id,))

    @classmethod
    def add_message(cls, case_id, body, sender_id=None):
        kind = "user" if sender_id else "system"
        Database.execute("INSERT INTO chat_messages (case_id, sender_id, kind, body) VALUES (%s,%s,%s,%s)",
                         (case_id, sender_id, kind, body))

    # ---------- handover ----------

    @classmethod
    def taken_slots(cls, recovery_point_id, except_case_id):
        rows = Database.fetch_all(
            "SELECT slot_at FROM recovery_cases WHERE recovery_point_id = %s AND slot_at IS NOT NULL AND id <> %s",
            (recovery_point_id, except_case_id))
        return {row["slot_at"].strftime("%Y-%m-%d %H:%M") for row in rows}

    @classmethod
    def book_slot(cls, case_id, slot_at):
        Database.execute("UPDATE recovery_cases SET slot_at = %s, stage = GREATEST(stage, 3) WHERE id = %s",
                         (slot_at, case_id))

    @classmethod
    def mark_handed_over(cls, case_id):
        Database.execute("UPDATE recovery_cases SET stage = 4 WHERE id = %s", (case_id,))
        Database.execute(
            "UPDATE found_reports SET status = 'recovered' WHERE id = "
            "(SELECT found_report_id FROM ownership_claims WHERE id = (SELECT claim_id FROM recovery_cases WHERE id = %s))",
            (case_id,))
        Database.execute(
            "UPDATE lost_reports SET status = 'recovered' WHERE id = "
            "(SELECT lost_report_id FROM ownership_claims WHERE id = (SELECT claim_id FROM recovery_cases WHERE id = %s))",
            (case_id,))
