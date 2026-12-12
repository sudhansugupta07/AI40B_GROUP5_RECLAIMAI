from datetime import datetime
from flask import render_template, request, redirect, url_for, flash
from app.controllers.report_helpers import ReportHelpers
from app.controllers.roles_controller import AccessControl
from app.controllers.alert_service import AlertService
from app.models.found_report_model import FoundReportModel
from app.models.recovery_point_model import RecoveryPointModel
from app.models.report_image_model import ReportImageModel


class ReportFoundController:

    def __init__(self):
        self.access = AccessControl()

    def _render(self, form=None, errors=None, warn=False, status=200):
        return render_template("report_found.html", form=form or {"custody": "held"}, errors=errors or {},
                               warn_marks=warn, categories=ReportHelpers.CATEGORIES,
                               points=RecoveryPointModel.all_points()), status

    def index(self):
        return self._render()

    def submit(self):
        form = {key: request.form.get(key, "").strip()
                for key in ("category", "datetime", "location", "description", "custody", "recovery")}
        found_at = ReportHelpers.parse_datetime(form["datetime"])
        custody = form["custody"] if form["custody"] in ("held", "dropped") else "held"
        form["custody"] = custody

        point = RecoveryPointModel.find(int(form["recovery"])) if form["recovery"].isdigit() else None

        errors, warn = {}, False
        if form["category"] not in ReportHelpers.CATEGORIES:
            errors["category"] = "Choose a category."
        if not found_at:
            errors["datetime"] = "Enter when you found it."
        elif found_at > datetime.now():
            errors["datetime"] = "The date cannot be in the future."
        if not form["location"]:
            errors["location"] = "Tell us where you found it."
        if len(form["description"]) < 10:
            errors["description"] = "Describe the item (at least 10 characters)."
        elif ReportHelpers.MARK_WORDS.search(form["description"]):
            warn = True                                   # identifying marks stay private for ownership checks
            errors["description"] = "Please remove identifying marks from the description."
        if custody == "dropped" and not (point and point["verified"]):
            errors["recovery"] = "Choose a verified recovery point."
        if errors:
            flash("Please fix the highlighted fields.", "error")
            return self._render(form, errors, warn, 400)

        report_id = FoundReportModel.create(
            user_id=self.access.current_user_id(),
            category=form["category"],
            found_at=found_at,
            location=form["location"],
            description=form["description"],
            custody=custody,
            recovery_point_id=point["id"] if point else None,
        )
        ReportImageModel.add_many("found", report_id, ReportHelpers.save_images(request.files.getlist("photos")))

        AlertService().for_found(report_id)                    # alert owners of matching lost reports
        flash(f"Found report FR-{report_id} submitted. Thank you for helping.")
        return redirect(url_for("auth.dashboard"))
