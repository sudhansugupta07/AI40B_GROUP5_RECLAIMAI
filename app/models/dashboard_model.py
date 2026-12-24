from app.database import Database


class DashboardModel:
    """The four numbers at the top of the dashboard, for one user."""

    @classmethod
    def stats(cls, user_id, threshold):
        one = lambda sql, params: Database.fetch_one(sql, params)["n"]
        active = one(
            "SELECT (SELECT COUNT(*) FROM lost_reports WHERE user_id = %s AND status = 'open' AND removed = 0) + "
            "(SELECT COUNT(*) FROM found_reports WHERE user_id = %s AND status = 'open' AND removed = 0) AS n",
            (user_id, user_id))
        matches = one(
            "SELECT COUNT(*) AS n FROM match_alerts a "
            "JOIN found_reports f ON f.id = a.found_report_id AND f.removed = 0 "
            "JOIN lost_reports l ON l.id = a.lost_report_id AND l.removed = 0 "
            "WHERE a.user_id = %s AND a.score >= %s", (user_id, threshold))
        claims = one(
            "SELECT COUNT(*) AS n FROM ownership_claims cl "
            "LEFT JOIN recovery_cases rc ON rc.claim_id = cl.id "
            "WHERE cl.user_id = %s AND (cl.stage IN ('Submitted', 'Under Review', 'Verification') OR (cl.stage = 'Approved' AND rc.stage < 4))",
            (user_id,))
        recovered = one(
            "SELECT (SELECT COUNT(*) FROM lost_reports WHERE user_id = %s AND status = 'recovered') + "
            "(SELECT COUNT(*) FROM found_reports WHERE user_id = %s AND status = 'recovered') AS n",
            (user_id, user_id))
        return {"active": active, "matches": matches, "claims": claims, "recovered": recovered}