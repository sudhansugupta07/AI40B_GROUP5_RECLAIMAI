from flask import render_template, request, redirect, url_for, abort, flash
from app.controllers.sample_data import SampleData
from app.controllers.roles_controller import AccessControl


class ModerationController:
    """Sprint 3 - Story 1.4 Admin moderation."""

    SPAM_WORDS = ("giveaway", "click link", "free ", "lottery", "whatsapp me")
    REPORT_ACTIONS = ("flag", "unflag", "remove", "restore")
    ACCOUNT_ACTIONS = ("suspend", "reactivate")
    FAILED_VERIFICATION_LIMIT = 3          # accounts at or above this are auto-flagged

    def __init__(self):
        self.access = AccessControl()

    # ---------- helpers ----------

    def _reports(self):
        flagged = set(SampleData.get_state("mod_flagged", []))
        removed = set(SampleData.get_state("mod_removed", []))
        reports = []
        for report in SampleData.reports():
            auto_flag = any(word in report["description"].lower() for word in self.SPAM_WORDS)
            reports.append(dict(report, flagged=auto_flag or report["id"] in flagged,
                                removed=report["id"] in removed))
        return reports

    def _users(self):
        suspended = set(SampleData.get_state("mod_suspended", []))
        return [dict(u, status="suspended" if u["id"] in suspended else "active",
                     auto_flag=u["failed_verifications"] >= self.FAILED_VERIFICATION_LIMIT)
                for u in SampleData.USERS.values()]

    # ---------- actions ----------

    def index(self):
        tab = request.args.get("tab", "reports")
        only_flagged = request.args.get("flagged") == "1"
        reports = self._reports()
        if only_flagged:
            reports = [r for r in reports if r["flagged"] or r["removed"]]
        return render_template("moderation.html", reports=reports, users=self._users(),
                               log=SampleData.get_state("audit_log", [])[:25], tab=tab,
                               only_flagged=only_flagged, all_users=SampleData.USERS)

    def report_action(self, report_id, action):
        if report_id not in {r["id"] for r in SampleData.reports()} or action not in self.REPORT_ACTIONS:
            abort(404)

        # TODO (Sunday): update the report status in MySQL
        flagged = set(SampleData.get_state("mod_flagged", []))
        removed = set(SampleData.get_state("mod_removed", []))
        {"flag": flagged.add, "unflag": flagged.discard,
         "remove": removed.add, "restore": removed.discard}[action](report_id)
        SampleData.set_state("mod_flagged", sorted(flagged))
        SampleData.set_state("mod_removed", sorted(removed))

        SampleData.log_action(self.access.current_user_id(), f"Report {action}", report_id)
        flash(f"{report_id}: {action} done")
        return redirect(url_for("moderation.index"))

    def account_action(self, user_id, action):
        user = SampleData.USERS.get(user_id)
        if not user or action not in self.ACCOUNT_ACTIONS or user["role"] == "admin":
            abort(400)

        # TODO (Sunday): update the account status in MySQL
        suspended = set(SampleData.get_state("mod_suspended", []))
        (suspended.add if action == "suspend" else suspended.discard)(user_id)
        SampleData.set_state("mod_suspended", sorted(suspended))

        SampleData.log_action(self.access.current_user_id(), f"Account {action}", user["name"])
        flash(f"{user['name']}: {action} done")
        return redirect(url_for("moderation.index", tab="accounts"))