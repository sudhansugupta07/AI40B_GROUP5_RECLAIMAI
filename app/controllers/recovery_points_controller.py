from datetime import datetime
from flask import render_template, request, redirect, url_for, abort, flash
from app.controllers.roles_controller import AccessControl
from app.controllers.status_service import StatusService
from app.controllers.trust_service import TrustService
from app.database import Database
from app.models.audit_log_model import AuditLogModel
from app.models.handover_model import HandoverModel
from app.models.recovery_case_model import RecoveryCaseModel
from app.models.recovery_point_model import RecoveryPointModel


class RecoveryPointsController:
    """Sprint 3 - Story 2.4 Verified recovery points (MySQL)."""

    POINT_TYPES = ["Police", "Community", "Campus", "Shop"]

    def __init__(self):
        self.access = AccessControl()

    def _back(self, message, category="success"):
        flash(message, category)
        return redirect(url_for("recovery_points.index"))

    # ---------- actions ----------

    def index(self):
        role, user_id = self.access.current_role(), self.access.current_user_id()
        points = RecoveryPointModel.all_points()
        shown = points if role == "admin" else [p for p in points if p["verified"]]
        return render_template("recovery_points.html", points=shown,
                               verified=[p for p in points if p["verified"]],
                               handovers=HandoverModel.visible_to(user_id, role),
                               claims=HandoverModel.claims_for(user_id, role), role=role,
                               point_types=self.POINT_TYPES)

    def add_point(self):
        form = request.form
        if not (form.get("name") and form.get("address") and form.get("phone")):
            return self._back("Name, address and contact are required.", "error")
        point_type = form.get("type") if form.get("type") in self.POINT_TYPES else "Community"
        RecoveryPointModel.create(name=form["name"].strip(), address=form["address"].strip(), type=point_type,
                                  phone=form["phone"].strip(), lat=27.7172, lng=85.3240, verified=0)
        AuditLogModel.log(self.access.current_user_id(), "Recovery point added", form["name"])
        return self._back("Recovery point added. Verify it to make it selectable.")

    def toggle_verify(self, point_id):
        point = RecoveryPointModel.find(point_id)
        if not point:
            abort(404)
        verified = 0 if point["verified"] else 1
        RecoveryPointModel.update(point_id, verified=verified)
        state = "verified" if verified else "unverified"
        AuditLogModel.log(self.access.current_user_id(), f"Recovery point {state}", point["name"])
        return self._back(f"{point['name']} is now {state}.")

    def schedule_handover(self):
        user_id, role = self.access.current_user_id(), self.access.current_role()
        point_id = request.form.get("point_id", type=int) or 0
        point = RecoveryPointModel.find(point_id)
        if not point or not point["verified"]:                 # only VERIFIED points can be selected
            return self._back("Please choose a verified recovery point.", "error")

        claim_ref = request.form.get("claim_id", "")
        claim = next((c for c in HandoverModel.claims_for(user_id, role) if c["id"] == claim_ref), None)
        if not claim:
            return self._back("Choose one of your verified claims.", "error")
        try:
            when = datetime.strptime(request.form.get("when", ""), "%Y-%m-%dT%H:%M")
        except ValueError:
            return self._back("Pick a valid date and time.", "error")
        if when <= datetime.now():
            return self._back("The handover time must be in the future.", "error")

        claim_id = int(claim_ref.split("-")[1])
        HandoverModel.create(claim_id=claim_id, recovery_point_id=point["id"], scheduled_for=when, booked_by=user_id)
        HandoverModel.sync_case(claim_id, point["id"], when)
        for person in {c["user_id"] for c in Database.fetch_all(
                "SELECT cl.user_id FROM ownership_claims cl WHERE cl.id = %s UNION SELECT f.user_id FROM ownership_claims cl "
                "JOIN found_reports f ON f.id = cl.found_report_id WHERE cl.id = %s", (claim_id, claim_id))} - {user_id}:
            StatusService.notify(person, "A handover was booked", f"{when.strftime('%a %d %b, %H:%M')} at {point['name']}.", "/recovery-points")
        return self._back("Handover scheduled.")

    def confirm_handover(self, handover_id):
        handover = HandoverModel.find(handover_id)
        if not handover:
            abort(404)
        HandoverModel.update(handover_id, status="Completed", confirmed_by=self.access.current_user_id())
        case = RecoveryCaseModel.for_claim(handover["claim_id"])
        if case:
            RecoveryCaseModel.mark_handed_over(case["id"])
            RecoveryCaseModel.add_message(case["id"], "Staff confirmed the handover. Case closed.")
            TrustService.award_recovery(case["id"])
            detail = RecoveryCaseModel.detail(case["id"])
            for person in {detail["claimant_id"], detail["finder_id"]}:
                StatusService.notify(person, "Item handed over", "Staff confirmed the handover. The case is closed. Thank you.", "/status")
        AuditLogModel.log(self.access.current_user_id(), "Handover confirmed", f"#{handover_id} CL-{handover['claim_id']}")
        return self._back("Handover confirmed as completed.")