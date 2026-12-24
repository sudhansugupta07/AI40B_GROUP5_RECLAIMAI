from app.database import Database


class TrustService:
    """Sprint 4 - trust score (story 1.5). Based only on what the system recorded (recoveries, claim outcomes,
    verification results) - never on ratings from other users."""

    BASE = 50
    POINTS = {"recovery_completed": 10, "claim_approved": 3, "verification_passed": 2,
              "claim_rejected": -10, "verification_failed": -5}
    LABELS = {"recovery_completed": "Item recovered and handed over", "claim_approved": "Claim approved",
              "verification_passed": "Passed the private questions", "claim_rejected": "Claim rejected",
              "verification_failed": "Failed the private questions"}

    @staticmethod
    def level(score):
        return ("Highly trusted" if score >= 80 else "Trusted" if score >= 60
                else "Building trust" if score >= 40 else "Low trust")

    @classmethod
    def record(cls, user_id, event, ref):
        """Each (user, event, ref) is counted once, so repeating an action never inflates the score."""
        Database.execute("INSERT IGNORE INTO trust_events (user_id, event, points, ref) VALUES (%s,%s,%s,%s)",
                         (user_id, event, cls.POINTS[event], str(ref)))
        cls.recalculate(user_id)

    @classmethod
    def recalculate(cls, user_id):
        total = Database.fetch_one("SELECT COALESCE(SUM(points), 0) AS n FROM trust_events WHERE user_id = %s", (user_id,))["n"]
        Database.execute("UPDATE users SET trust_score = %s WHERE id = %s", (max(0, min(100, cls.BASE + int(total))), user_id))

    @classmethod
    def award_recovery(cls, case_id):
        """Both the owner and the finder earn points when staff confirm the handover."""
        row = Database.fetch_one(
            "SELECT cl.user_id AS claimant_id, f.user_id AS finder_id FROM recovery_cases rc "
            "JOIN ownership_claims cl ON cl.id = rc.claim_id JOIN found_reports f ON f.id = cl.found_report_id "
            "WHERE rc.id = %s", (case_id,))
        if row:
            for user_id in {row["claimant_id"], row["finder_id"]}:
                cls.record(user_id, "recovery_completed", f"CASE-{case_id}")

    @classmethod
    def events(cls, user_id, limit=20):
        rows = Database.fetch_all("SELECT event, points, ref, created_at FROM trust_events WHERE user_id = %s "
                                  "ORDER BY id DESC LIMIT %s", (user_id, limit))
        for row in rows:
            row["label"] = cls.LABELS.get(row["event"], row["event"])
        return rows

    @classmethod
    def summary(cls, user_id):
        counts = {row["event"]: row["n"] for row in Database.fetch_all(
            "SELECT event, COUNT(*) AS n FROM trust_events WHERE user_id = %s GROUP BY event", (user_id,))}
        return {"recoveries": counts.get("recovery_completed", 0), "approved": counts.get("claim_approved", 0),
                "rejected": counts.get("claim_rejected", 0), "failed": counts.get("verification_failed", 0),
                "verified": counts.get("verification_passed", 0)}

    @classmethod
    def backfill(cls):
        """Scores for activity that happened before the trust score existed. Safe to run again."""
        for row in Database.fetch_all(
                "SELECT rc.id, cl.user_id AS claimant_id, f.user_id AS finder_id FROM recovery_cases rc "
                "JOIN ownership_claims cl ON cl.id = rc.claim_id JOIN found_reports f ON f.id = cl.found_report_id "
                "WHERE rc.stage >= 4"):
            cls.award_recovery(row["id"])
        for row in Database.fetch_all("SELECT id, user_id, stage FROM ownership_claims WHERE stage IN ('Approved','Rejected')"):
            cls.record(row["user_id"], "claim_approved" if row["stage"] == "Approved" else "claim_rejected", f"CL-{row['id']}")
        for row in Database.fetch_all(
                "SELECT u.id, u.failed_verifications AS n FROM users u WHERE u.failed_verifications > 0 AND NOT EXISTS "
                "(SELECT 1 FROM trust_events t WHERE t.user_id = u.id AND t.event = 'verification_failed')"):
            for i in range(row["n"]):
                cls.record(row["id"], "verification_failed", f"earlier-{i + 1}")
