from flask import render_template, request, redirect, url_for, flash
from app.controllers.sample_data import SampleData
from app.controllers.roles_controller import AccessControl


class NotificationController:
    """Sprint 3 - Story 4.4 Potential match alerts."""

    DEFAULT_SETTINGS = {"threshold": 60, "email": False}
    THRESHOLDS = [40, 50, 60, 70, 80, 90]

    def __init__(self):
        self.access = AccessControl()

    # ---------- helpers ----------

    def _settings(self):
        return SampleData.get_state("alert_settings", dict(self.DEFAULT_SETTINGS))

    def _items(self):
        """One alert per potential match that scores at or above the user's threshold."""
        # TODO (Sunday): load matches for this user from MySQL
        user_id, threshold = self.access.current_user_id(), self._settings()["threshold"]
        read_ids = set(SampleData.get_state("alerts_read", []))
        items = [{"id": m["id"], "title": f"Potential match: {m['item']}", "score": m["score"],
                  "created": m["created"], "read": m["id"] in read_ids,
                  "text": f"{m['lost']} may match {m['found']} ({m['score']}% similar)."}
                 for m in SampleData.match_samples()
                 if m["user_id"] == user_id and m["score"] >= threshold]
        return sorted(items, key=lambda n: n["created"], reverse=True)

    def unread_count(self):
        """Used by base.html to show the number next to 'Alerts'."""
        return sum(1 for n in self._items() if not n["read"])

    # ---------- actions ----------

    def index(self):
        show = request.args.get("show", "all")
        items = self._items()
        if show == "unread":
            items = [n for n in items if not n["read"]]
        return render_template("notification.html", items=items, settings=self._settings(),
                               show=show, thresholds=self.THRESHOLDS)

    def mark_read(self, nid):
        SampleData.set_state("alerts_read", sorted(set(SampleData.get_state("alerts_read", [])) | {nid}))
        return redirect(url_for("notifications.index"))

    def mark_all(self):
        SampleData.set_state("alerts_read", [n["id"] for n in self._items()])
        return redirect(url_for("notifications.index"))

    def save_settings(self):
        try:
            threshold = max(10, min(100, int(request.form.get("threshold", 60))))
        except ValueError:
            threshold = self.DEFAULT_SETTINGS["threshold"]

        # TODO (Sunday): save alert settings against the user in MySQL
        SampleData.set_state("alert_settings", {"threshold": threshold, "email": request.form.get("email") == "on"})
        flash("Alert settings saved.")
        return redirect(url_for("notifications.index"))