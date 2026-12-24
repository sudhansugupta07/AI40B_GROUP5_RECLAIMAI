from flask import request
from app.controllers.email_service import EmailService
from app.database import Database
from app.models.support_models import StatusUpdateModel


class StatusService:
    """Story 24: a report's journey (Reported > Matched > Claimed > Verified > Approved > Handover > Recovered),
    worked out from what is saved in MySQL, plus automatic notifications when something changes."""

    LOST_STEPS = ["Reported", "Matched", "Claimed", "Verified", "Approved", "Handover", "Recovered"]
    FOUND_STEPS = ["Reported", "Claimed", "Verified", "Approved", "Handover", "Recovered"]

    @staticmethod
    def notify(user_id, title, body, link=None):
        StatusUpdateModel.notify(user_id, title, body, link)
        user = Database.fetch_one("SELECT email FROM users WHERE id = %s", (user_id,))
        if user:
            url = request.host_url.rstrip("/") + link if link else request.host_url
            EmailService.send(user["email"], "ReclaimAI: " + title, f"{body}\n\nOpen: {url}")

    # ---------- the journey of one report ----------

    @classmethod
    def _claim_dates(cls, claim_id):
        """When the claim reached each stage (first time)."""
        rows = Database.fetch_all("SELECT stage, MIN(created_at) AS at FROM claim_history WHERE claim_id = %s GROUP BY stage", (claim_id,))
        return {r["stage"]: r["at"] for r in rows}

    @classmethod
    def journey(cls, kind, report):
        """Returns {'steps': [{'name', 'done', 'at'}], 'current': name, 'history': [...]}."""
        if kind == "lost":
            claim = Database.fetch_one("SELECT id, stage FROM ownership_claims WHERE lost_report_id = %s "
                                       "ORDER BY FIELD(stage,'Approved','Verification','Under Review','Submitted','Rejected'), id DESC LIMIT 1",
                                       (report["id"],))
            matched = Database.fetch_one("SELECT MIN(computed_at) AS at FROM match_results WHERE lost_report_id = %s AND total >= 40",
                                         (report["id"],))
        else:
            claim = Database.fetch_one("SELECT id, stage FROM ownership_claims WHERE found_report_id = %s "
                                       "ORDER BY FIELD(stage,'Approved','Verification','Under Review','Submitted','Rejected'), id DESC LIMIT 1",
                                       (report["id"],))
            matched = None

        dates = cls._claim_dates(claim["id"]) if claim else {}
        case = Database.fetch_one("SELECT id, stage, updated_at FROM recovery_cases WHERE claim_id = %s", (claim["id"],)) if claim else None
        handover = Database.fetch_one("SELECT MIN(created_at) AS at FROM handovers WHERE claim_id = %s", (claim["id"],)) if claim else None

        reached = {"Reported": report["created_at"],
                   "Matched": matched["at"] if matched and matched["at"] else None,
                   "Claimed": dates.get("Submitted"),
                   "Verified": dates.get("Verification"),
                   "Approved": dates.get("Approved"),
                   "Handover": (handover["at"] if handover and handover["at"] else None) or (case["updated_at"] if case and case["stage"] >= 3 else None),
                   "Recovered": case["updated_at"] if case and case["stage"] >= 4 else None}
        names = cls.LOST_STEPS if kind == "lost" else cls.FOUND_STEPS
        steps = [{"name": n, "done": reached.get(n) is not None, "at": reached.get(n)} for n in names]
        current = next((s["name"] for s in reversed(steps) if s["done"]), "Reported")
        rejected = claim is not None and claim["stage"] == "Rejected"
        return {"steps": steps, "current": current, "rejected": rejected, "claim_id": claim["id"] if claim else None}

    @classmethod
    def for_user(cls, user_id):
        """Every non-draft report of the user with its journey, newest first."""
        items = []
        for kind, table in (("lost", "lost_reports"), ("found", "found_reports")):
            for report in Database.fetch_all(f"SELECT * FROM `{table}` WHERE user_id = %s AND removed = 0 "
                                             + ("AND status <> 'draft' " if kind == "lost" else "") + "ORDER BY id DESC", (user_id,)):
                journey = cls.journey(kind, report)
                items.append({"kind": kind, "ref": ("LR-" if kind == "lost" else "FR-") + str(report["id"]), "report": report, **journey})
        items.sort(key=lambda i: i["report"]["created_at"], reverse=True)
        return items

    @classmethod
    def latest(cls, user_id):
        items = cls.for_user(user_id)
        return items[0] if items else None