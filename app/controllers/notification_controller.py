from flask import render_template, request, redirect, url_for, flash
from app.controllers.roles_controller import AccessControl
from app.models.alert_model import AlertSettingsModel, MatchAlertModel
from app.models.report_model import TIME_FORMAT
from app.models.support_models import StatusUpdateModel


class NotificationController:
    """Sprint 3 - Story 4.4 Potential match alerts (MySQL)."""

    DEFAULT_SETTINGS = AlertSettingsModel.DEFAULTS
    THRESHOLDS = [40, 50, 60, 70, 80, 90]

    def __init__(self):
        self.access = AccessControl()

    # ---------- helpers ----------

    def _settings(self):
        return AlertSettingsModel.for_user(self.access.current_user_id())

    def _items(self):
        """One alert per potential match that scores at or above the user's threshold."""
        rows = MatchAlertModel.for_user(self.access.current_user_id(), self._settings()["threshold"])
        return [{"id": r["id"], "score": r["score"], "read": bool(r["is_read"]),
                 "created": r["created_at"].strftime(TIME_FORMAT),
                 "title": f"Potential match: {r['category']} - {r['found_description'][:40]}",
                 "text": f"LR-{r['lost_report_id']} may match FR-{r['found_report_id']} ({r['score']}% similar)."}
                for r in rows]

    def _updates(self):
        return [{"id": u["id"], "title": u["title"], "text": u["body"], "link": u["link"], "read": bool(u["is_read"]),
                 "created": u["created_at"].strftime(TIME_FORMAT)} for u in StatusUpdateModel.for_user(self.access.current_user_id())]

    def unread_count(self):
        """Used by base.html to show the number next to 'Alerts' (match alerts + status updates)."""
        user_id = self.access.current_user_id()
        return MatchAlertModel.unread_count(user_id, self._settings()["threshold"]) + StatusUpdateModel.unread_count(user_id)

    # ---------- actions ----------

    def index(self):
        show = request.args.get("show", "all")
        items = self._items()
        updates = self._updates()
        if show == "unread":
            items = [n for n in items if not n["read"]]
            updates = [n for n in updates if not n["read"]]
        return render_template("notification.html", items=items, updates=updates, settings=self._settings(),
                               show=show, thresholds=self.THRESHOLDS)

    def mark_update_read(self, uid):
        StatusUpdateModel.mark_read(self.access.current_user_id(), uid)
        return redirect(url_for("notifications.index"))

    def mark_read(self, nid):
        MatchAlertModel.mark_read(self.access.current_user_id(), nid)
        return redirect(url_for("notifications.index"))

    def mark_all(self):
        MatchAlertModel.mark_all(self.access.current_user_id(), self._settings()["threshold"])
        StatusUpdateModel.mark_all(self.access.current_user_id())
        return redirect(url_for("notifications.index"))

    def save_settings(self):
        try:
            threshold = max(10, min(100, int(request.form.get("threshold", 60))))
        except ValueError:
            threshold = self.DEFAULT_SETTINGS["threshold"]
        AlertSettingsModel.save(self.access.current_user_id(), threshold, request.form.get("email") == "on")
        flash("Alert settings saved.")
        return redirect(url_for("notifications.index"))
