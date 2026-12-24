from datetime import datetime
from flask import render_template, request, redirect, url_for, flash
from app.controllers.report_helpers import ReportHelpers
from app.controllers.roles_controller import AccessControl
from app.models.lost_report_model import LostReportModel
from app.controllers.alert_service import AlertService
from app.controllers.attribute_extraction_controller import AttributeExtractionController
from app.models.attribute_model import LostAttributeModel
from app.models.report_image_model import ReportImageModel


class ReportLostController:

    CONTACTS = ["In-app messaging only", "Email", "Phone"]

    def __init__(self):
        self.access = AccessControl()

    def _render(self, form=None, errors=None, status=200):
        return render_template("report_lost.html", form=form or {}, errors=errors or {},
                               categories=ReportHelpers.CATEGORIES, contacts=self.CONTACTS), status

    def index(self):
        return self._render()

    def submit(self):
        form = {key: request.form.get(key, "").strip()
                for key in ("category", "datetime", "location", "description", "marks", "contact")}
        is_draft = request.form.get("action") == "draft"
        lost_at = ReportHelpers.parse_datetime(form["datetime"])

        errors = {}
        if not is_draft:
            if form["category"] not in ReportHelpers.CATEGORIES:
                errors["category"] = "Choose a category."
            if not lost_at:
                errors["datetime"] = "Enter when you lost it."
            elif lost_at > datetime.now():
                errors["datetime"] = "The date cannot be in the future."
            if not form["location"]:
                errors["location"] = "Tell us where you lost it."
            if len(form["description"]) < 10:
                errors["description"] = "Describe the item (at least 10 characters)."
        if errors:
            flash("Please fix the highlighted fields.", "error")
            return self._render(form, errors, 400)

        report_id = LostReportModel.create(
            user_id=self.access.current_user_id(),
            category=form["category"] or "Other",
            lost_at=lost_at or datetime.now(),
            location=form["location"],
            description=form["description"],
            unique_marks=form["marks"] or None,
            contact_pref=form["contact"] if form["contact"] in self.CONTACTS else self.CONTACTS[0],
            status="draft" if is_draft else "open",
        )
        ReportImageModel.add_many("lost", report_id, ReportHelpers.save_images(request.files.getlist("photos")))

        extracted = AttributeExtractionController().extract(form["description"])
        # keep the colour exactly as the owner wrote it (e.g. "silver"), not the normalised "grey"
        known = set(AttributeExtractionController.COLOURS) | set(AttributeExtractionController.COLOUR_ALIASES)
        written = next((w for w in form["description"].lower().replace(",", " ").split() if w in known), "")
        LostAttributeModel.save_many(report_id, {"unique_marks": form["marks"], "colour": written,
                                                 "brand": extracted["brand"], "model": extracted["model"]})
        ReportHelpers.enrich("lost", report_id, form["location"], form["description"], form["category"] or "Other")
        if not is_draft:
            AlertService().for_lost(report_id)                 # alert the owner of any matching found item

        flash(f"Draft saved (LR-{report_id})." if is_draft else f"Lost report LR-{report_id} submitted. We'll look for matches.")
        return redirect(url_for("auth.dashboard") if not is_draft else url_for("report_lost.index"))
