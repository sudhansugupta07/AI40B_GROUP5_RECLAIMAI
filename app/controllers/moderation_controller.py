from flask import render_template, request, redirect, url_for, abort, flash
from app.controllers.roles_controller import AccessControl
from app.models.audit_log_model import AuditLogModel
from app.models.report_model import ReportModel
from app.models.support_models import ChatReportModel
from app.models.user_model import UserModel


class ModerationController:
    """Sprint 3 - Story 1.4 Admin moderation (MySQL)."""

    SPAM_WORDS = ("giveaway", "click link", "free ", "lottery", "whatsapp me")
    REPORT_ACTIONS = ("flag", "unflag", "remove", "restore")
    ACCOUNT_ACTIONS = ("suspend", "reactivate")
    FAILED_VERIFICATION_LIMIT = 3          # accounts at or above this are auto-flagged

    def __init__(self):
        self.access = AccessControl()

    # ---------- helpers ----------

    def _reports(self):
        reports = []
        for report in ReportModel.all_reports():
            auto_flag = any(word in report["description"].lower() for word in self.SPAM_WORDS)
            reports.append(dict(report, flagged=auto_flag or report["flagged"]))
        return reports

    def _users(self):
        return [dict(u, auto_flag=u["failed_verifications"] >= self.FAILED_VERIFICATION_LIMIT)
                for u in UserModel.all_users()]

    # ---------- actions ----------

    def index(self):
        tab = request.args.get("tab", "reports")
        only_flagged = request.args.get("flagged") == "1"
        reports = self._reports()
        if only_flagged:
            reports = [r for r in reports if r["flagged"] or r["removed"]]
        return render_template("moderation.html", reports=reports, users=self._users(),
                               log=AuditLogModel.recent(25), tab=tab, chat_reports=ChatReportModel.open_and_recent(),
                               only_flagged=only_flagged, all_users=UserModel.users_by_id())

    def report_action(self, report_id, action):
        if action not in self.REPORT_ACTIONS or not ReportModel.exists(report_id):
            abort(404)
        column, value = {"flag": ("flagged", True), "unflag": ("flagged", False),
                         "remove": ("removed", True), "restore": ("removed", False)}[action]
        ReportModel.set_column(report_id, column, value)
        AuditLogModel.log(self.access.current_user_id(), f"Report {action}", report_id)
        flash(f"{report_id}: {action} done")
        return redirect(url_for("moderation.index"))

    def review_chat(self, report_id):
        ChatReportModel.update(report_id, status="reviewed")
        AuditLogModel.log(self.access.current_user_id(), "Chat report reviewed", f"#{report_id}")
        flash("Chat report marked as reviewed.")
        return redirect(url_for("moderation.index", tab="chats"))

    def account_action(self, user_id, action):
        user = UserModel.find(user_id)
        if not user or action not in self.ACCOUNT_ACTIONS or user["role"] == "admin":
            abort(400)
        UserModel.set_status(user_id, "suspended" if action == "suspend" else "active")
        AuditLogModel.log(self.access.current_user_id(), f"Account {action}", user["name"])
        flash(f"{user['name']}: {action} done")
        return redirect(url_for("moderation.index", tab="accounts"))