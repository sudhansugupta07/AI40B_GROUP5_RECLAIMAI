from datetime import datetime
from flask import render_template, request, redirect, url_for, flash, abort
from app.controllers.alert_service import AlertService
from app.controllers.report_helpers import ReportHelpers
from app.controllers.roles_controller import AccessControl
from app.models.lost_report_model import LostReportModel
from app.models.report_image_model import ReportImageModel
from app.models.vault_model import VaultModel


class VaultController:
    """Sprint 4 - registered belongings vault (story 2.5). Items are private to their owner."""

    def __init__(self):
        self.access = AccessControl()

    # ---------- helpers ----------

    def _fields(self):
        form = request.form
        return {"name": form.get("name", "").strip()[:100], "category": form.get("category", ""),
                "description": form.get("description", "").strip() or None,
                "identifying_details": form.get("identifying_details", "").strip()[:255] or None,
                "usual_location": form.get("usual_location", "").strip()[:255] or None}

    def _item(self, item_id):
        item = VaultModel.owned(item_id, self.access.current_user_id())
        if not item:
            abort(404)                   # somebody else's item looks the same as one that does not exist
        return item

    def _back(self, message, category="success"):
        flash(message, category)
        return redirect(url_for("vault.index"))

    # ---------- actions ----------

    def index(self):
        return render_template("vault.html", items=VaultModel.for_user(self.access.current_user_id()),
                               categories=ReportHelpers.CATEGORIES)

    def add(self):
        fields = self._fields()
        if not fields["name"] or fields["category"] not in ReportHelpers.CATEGORIES:
            return self._back("Give the item a name and pick a category.", "error")
        photos = ReportHelpers.save_images(request.files.getlist("photo"))
        VaultModel.create(user_id=self.access.current_user_id(), photo=photos[0] if photos else None, **fields)
        return self._back(f"{fields['name']} added to your vault.")

    def update(self, item_id):
        item = self._item(item_id)
        fields = self._fields()
        if not fields["name"] or fields["category"] not in ReportHelpers.CATEGORIES:
            return self._back("Give the item a name and pick a category.", "error")
        photos = ReportHelpers.save_images(request.files.getlist("photo"))
        if photos:
            fields["photo"] = photos[0]
        VaultModel.update(item["id"], **fields)
        return self._back("Item updated.")

    def delete(self, item_id):
        item = self._item(item_id)
        VaultModel.delete(item["id"])
        return self._back(f"{item['name']} removed from your vault.")

    def to_lost_report(self, item_id):
        """One action: the saved details become a lost report (ready for matching)."""
        item = self._item(item_id)
        location = request.form.get("location", "").strip() or item["usual_location"] or "Not specified (from vault)"
        description = item["name"] + (f". {item['description']}" if item["description"] else "")
        report_id = LostReportModel.create(
            user_id=item["user_id"], category=item["category"], lost_at=datetime.now().replace(second=0, microsecond=0),
            location=location, description=description, unique_marks=item["identifying_details"],
            contact_pref="In-app messaging only", status="open")
        ReportHelpers.save_private_attributes(report_id, description, item["identifying_details"] or "")
        if item["photo"]:
            ReportImageModel.add_many("lost", report_id, [item["photo"]])
        AlertService().for_lost(report_id)
        flash(f"Lost report LR-{report_id} created from your vault item. We are looking for matches.")
        return redirect(url_for("auth.dashboard"))