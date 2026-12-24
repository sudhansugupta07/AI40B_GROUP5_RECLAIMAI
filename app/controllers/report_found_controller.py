from datetime import datetime
from flask import render_template, request, redirect, url_for, flash
from app.controllers.report_helpers import ReportHelpers
from app.controllers.roles_controller import AccessControl
from app.controllers.alert_service import AlertService
from app.models.found_report_model import FoundReportModel
from app.models.recovery_point_model import RecoveryPointModel
from app.controllers.status_service import StatusService
from app.models.report_image_model import ReportImageModel
from app.models.vault_model import VaultModel


class ReportFoundController:

    def __init__(self):
        self.access = AccessControl()

    def _render(self, form=None, errors=None, warn=False, status=200):
        return render_template("report_found.html", form=form or {"custody": "held"}, errors=errors or {},
                               warn_marks=warn, categories=ReportHelpers.CATEGORIES,
                               points=RecoveryPointModel.all_points()), status

    def _qr_item(self):
        """A finder who scanned a QR code gets the form pre-filled from the item (never its private details)."""
        token = request.values.get("qr", "")
        return VaultModel.by_token(token) if token else None

    def index(self):
        item = self._qr_item()
        if item:
            form = {"custody": "held", "category": item["category"], "qr": request.args.get("qr"),
                    "description": item["name"] + (f". {item['description']}" if item["description"] else "")}
            return self._render(form)
        return self._render()

    def submit(self):
        form = {key: request.form.get(key, "").strip()
                for key in ("category", "datetime", "location", "description", "custody", "recovery", "qr")}
        item = self._qr_item()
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
            vault_item_id=item["id"] if item else None,
        )
        ReportImageModel.add_many("found", report_id, ReportHelpers.save_images(request.files.getlist("photos")))

        ReportHelpers.enrich("found", report_id, form["location"], form["description"], form["category"])
        if item:                                                # tell the owner that their registered item was found
            StatusService.notify(item["user_id"], f"Your registered item was reported found",
                                 f"Someone scanned the QR code of '{item['name']}' and reported it as found (FR-{report_id}).",
                                 url_for("matching.index"))
        AlertService().for_found(report_id)                    # alert owners of matching lost reports
        flash(f"Found report FR-{report_id} submitted. Thank you for helping.")
        return redirect(url_for("auth.dashboard"))
