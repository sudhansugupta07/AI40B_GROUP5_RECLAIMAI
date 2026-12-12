from app.database import Database
from app.models.base_model import BaseModel
from app.models.report_model import TIME_FORMAT


class HandoverModel(BaseModel):
    table = "handovers"
    columns = ("claim_id", "recovery_point_id", "scheduled_for", "status", "booked_by", "confirmed_by")

    LIST_SQL = ("SELECT h.id, h.claim_id, h.scheduled_for, h.status, p.name AS point "
                "FROM handovers h JOIN recovery_points p ON p.id = h.recovery_point_id "
                "JOIN ownership_claims cl ON cl.id = h.claim_id JOIN found_reports f ON f.id = cl.found_report_id ")
    CLAIM_SQL = ("SELECT cl.id, cl.found_report_id, f.category, f.description FROM ownership_claims cl "
                 "JOIN found_reports f ON f.id = cl.found_report_id WHERE cl.status = 'verified' ")

    @staticmethod
    def _shape(rows):
        return [{"id": r["id"], "claim": f"CL-{r['claim_id']}", "point": r["point"],
                 "when": r["scheduled_for"].strftime(TIME_FORMAT), "status": r["status"]} for r in rows]

    @classmethod
    def visible_to(cls, user_id, role):
        if role in ("staff", "admin"):
            return cls._shape(Database.fetch_all(cls.LIST_SQL + "ORDER BY h.scheduled_for DESC"))
        return cls._shape(Database.fetch_all(
            cls.LIST_SQL + "WHERE cl.user_id = %s OR f.user_id = %s OR h.booked_by = %s ORDER BY h.scheduled_for DESC",
            (user_id, user_id, user_id)))

    @classmethod
    def claims_for(cls, user_id, role):
        if role == "admin":
            rows = Database.fetch_all(cls.CLAIM_SQL + "ORDER BY cl.id DESC")
        else:
            rows = Database.fetch_all(cls.CLAIM_SQL + "AND (cl.user_id = %s OR f.user_id = %s) ORDER BY cl.id DESC", (user_id, user_id))
        return [{"id": f"CL-{r['id']}", "item": r["category"], "reference": f"FR-{r['found_report_id']}"} for r in rows]

    @classmethod
    def sync_case(cls, claim_id, point_id, scheduled_for):
        """Keep the Recovery page in step with a booking made on the Recovery Points page."""
        Database.execute(
            "UPDATE recovery_cases SET recovery_point_id = %s, slot_at = %s, stage = GREATEST(stage, 3) "
            "WHERE claim_id = %s AND stage < 4", (point_id, scheduled_for, claim_id))