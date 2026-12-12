from flask import render_template, request, redirect, url_for, flash
from app.controllers.roles_controller import AccessControl
from app.models.alert_model import AlertSettingsModel, MatchAlertModel
from app.models.report_model import TIME_FORMAT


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

    def unread_count(self):
        """Used by base.html to show the number next to 'Alerts'."""
        return MatchAlertModel.unread_count(self.access.current_user_id(), self._settings()["threshold"])

    # ---------- actions ----------

    def index(self):
        show = request.args.get("show", "all")
        items = self._items()
        if show == "unread":
            items = [n for n in items if not n["read"]]
        return render_template("notification.html", items=items, settings=self._settings(),
                               show=show, thresholds=self.THRESHOLDS)

    def mark_read(self, nid):
        MatchAlertModel.mark_read(self.access.current_user_id(), nid)
        return redirect(url_for("notifications.index"))

    def mark_all(self):
        MatchAlertModel.mark_all(self.access.current_user_id(), self._settings()["threshold"])
        return redirect(url_for("notifications.index"))

    def save_settings(self):
        try:
            threshold = max(10, min(100, int(request.form.get("threshold", 60))))
        except ValueError:
            threshold = self.DEFAULT_SETTINGS["threshold"]
        AlertSettingsModel.save(self.access.current_user_id(), threshold, request.form.get("email") == "on")
        flash("Alert settings saved.")
        return redirect(url_for("notifications.index"))
