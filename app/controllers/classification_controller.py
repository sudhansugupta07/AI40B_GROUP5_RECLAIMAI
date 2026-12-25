import secrets
from datetime import datetime
from flask import render_template, request, redirect, url_for, flash, session, jsonify, abort
from app.controllers.alert_service import AlertService
from app.controllers.finder_matches import potential_owners
from app.controllers.classifier_service import CategoryClassifier
from app.controllers.report_helpers import ReportHelpers
from app.controllers.roles_controller import AccessControl
from app.models.found_report_model import FoundReportModel
from app.models.recovery_point_model import RecoveryPointModel
from app.models.report_image_model import ReportImageModel


class ClassificationController:

    CATEGORIES = [
        "Bag or backpack", "Phone or electronics", "Wallet or cards", "Keys",
        "Clothing", "Documents or ID", "Jewellery or watch", "Books or stationery", "Other",
    ]

    RECOVERY_POINTS = ["Block C Library Reception", "Main Gate Security Desk", "Block A Admin Office", "Block H Canteen Counter", "Block H Security Desk"]

    CUSTODY = {
        "personal": "Held personally by the finder",
        "recovery_point": "Dropped at a recovery point",
    }

    # this page's category names -> the categories used everywhere else
    CATEGORY_MAP = {"Bag or backpack": "Bag / Backpack", "Phone or electronics": "Electronics", "Wallet or cards": "Wallet / Cards",
                    "Keys": "Keys", "Clothing": "Clothing", "Documents or ID": "Documents", "Jewellery or watch": "Other",
                    "Books or stationery": "Other", "Other": "Other"}
    # ---------- helpers ----------

    def _new_reference(self):
        # Example: FND-20261207-K7QX2
        stamp = datetime.now().strftime("%Y%m%d")
        suffix = "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(5))
        return f"FND-{stamp}-{suffix}"

    def _validate(self, form):
        """Returns (errors dict, parsed found_at datetime or None)."""
        errors = {}
        found_at = None

        if form["category"] not in self.CATEGORIES:
            errors["category"] = "Choose a category."

        if len(form["description"]) < 10:
            errors["description"] = "Describe the item in at least 10 characters."
        elif len(form["description"]) > 500:
            errors["description"] = "Keep the description under 500 characters."

        if not form["location"]:
            errors["location"] = "Enter where you found the item."

        try:
            found_at = datetime.strptime(form["found_at"], "%Y-%m-%dT%H:%M")
            if found_at > datetime.now():
                errors["found_at"] = "The date and time found cannot be in the future."
        except ValueError:
            errors["found_at"] = "Enter the date and time you found the item."

        if form["custody"] not in self.CUSTODY:
            errors["custody"] = "Say whether you are holding the item or dropped it off."
        elif form["custody"] == "recovery_point" and form["recovery_point"] not in self.RECOVERY_POINTS:
            errors["recovery_point"] = "Choose which recovery point you dropped it at."

        return errors, found_at

    def _render_form(self, form, errors):
        return render_template(
            "classification.html",
            owners=potential_owners(AccessControl().current_user_id()),
            form=form,
            errors=errors,
            categories=self.CATEGORIES,
            recovery_points=self.RECOVERY_POINTS,
            now_value=datetime.now().strftime("%Y-%m-%dT%H:%M"),
        )

    # ---------- actions ----------

    def index(self):
        empty_form = {"category": "", "description": "", "location": "",
                      "found_at": "", "custody": "", "recovery_point": ""}
        return self._render_form(empty_form, {})

    def submit(self):
        form = {
            "category": request.form.get("category", "").strip(),
            "description": request.form.get("description", "").strip(),
            "location": request.form.get("location", "").strip(),
            "found_at": request.form.get("found_at", "").strip(),
            "custody": request.form.get("custody", "").strip(),
            "recovery_point": request.form.get("recovery_point", "").strip(),
        }

        errors, found_at = self._validate(form)
        if errors:
            flash("Please fix the highlighted fields.", "error")
            return self._render_form(form, errors)

        point = None
        if form["custody"] == "recovery_point":
            point = next((p for p in RecoveryPointModel.verified_points() if form["recovery_point"].lower() in p["name"].lower()), None)
        category = self.CATEGORY_MAP[form["category"]]
        report_id = FoundReportModel.create(
            user_id=AccessControl().current_user_id(), category=category, found_at=found_at, location=form["location"],
            description=form["description"], custody="dropped" if point else "held",
            recovery_point_id=point["id"] if point else None)

        images = session.get("report_images", [])           # photos added on the Upload page are attached now
        ReportImageModel.add_many("found", report_id, [img["file"] for img in images])
        session["report_images"] = []

        ReportHelpers.enrich("found", report_id, form["location"], form["description"], category)
        AlertService().for_found(report_id)                  # the report joins the real matching queue
        return redirect(url_for("classification.confirmation", reference=f"FR-{report_id}"))

    def confirmation(self, reference):
        row = FoundReportModel.with_point(int(reference[3:])) if reference[:3] == "FR-" and reference[3:].isdigit() else None
        access = AccessControl()
        if not row or (row["user_id"] != access.current_user_id() and access.current_role() not in ("staff", "admin")):
            flash("That report was not found. Submit a found report first.", "error")
            return redirect(url_for("classification.index"))
        report = {"reference": reference, "category": row["category"], "description": row["description"],
                  "location": row["location"], "found_at": row["found_at"].strftime("%d %b %Y, %I:%M %p"),
                  "custody": self.CUSTODY["recovery_point" if row["custody"] == "dropped" else "personal"],
                  "recovery_point": row["point_name"] or "", "submitted_at": row["created_at"].strftime("%d %b %Y, %I:%M %p")}
        return render_template("classification_confirmation.html", report=report,
                               owners=potential_owners(row["user_id"], row["id"]))

    def suggest_api(self):
        """Story 6: the AI suggestion (with its confidence) shown while the user types a description."""
        return jsonify(CategoryClassifier.suggest(request.args.get("text", "")))