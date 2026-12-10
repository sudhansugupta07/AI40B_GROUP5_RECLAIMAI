from flask import render_template, request, redirect, url_for, abort, flash
from app.controllers.sample_data import SampleData
from app.controllers.roles_controller import AccessControl


class RecoveryPointsController:
    """Sprint 3 - Story 2.4 Verified recovery points."""

    POINT_TYPES = ["Police", "Community", "Campus", "Shop"]

    def __init__(self):
        self.access = AccessControl()

    # ---------- helpers ----------

    def _points(self):
        # TODO (Sunday): load recovery points from MySQL
        overrides = SampleData.get_state("rp_verified", {})
        extra = SampleData.get_state("rp_extra", [])
        return [dict(p, verified=overrides.get(str(p["id"]), p["verified"]))
                for p in SampleData.RECOVERY_POINTS + extra]

    def _back(self, message, category="success"):
        flash(message, category)
        return redirect(url_for("recovery_points.index"))

    # ---------- actions ----------

    def index(self):
        role, points = self.access.current_role(), self._points()
        shown = points if role == "admin" else [p for p in points if p["verified"]]
        return render_template("recovery_points.html", points=shown,
                               verified=[p for p in points if p["verified"]],
                               handovers=SampleData.get_state("rp_handovers", []),
                               claims=list(SampleData.CLAIMS.values()), role=role,
                               point_types=self.POINT_TYPES)

    def add_point(self):
        form = request.form
        if not (form.get("name") and form.get("address") and form.get("phone")):
            return self._back("Name, address and contact are required.", "error")

        extra = list(SampleData.get_state("rp_extra", []))
        extra.append({"id": 100 + len(extra), "name": form["name"], "address": form["address"],
                      "type": form.get("type", "Community"), "phone": form["phone"],
                      "lat": 27.7172, "lng": 85.3240, "verified": False})
        SampleData.set_state("rp_extra", extra)

        SampleData.log_action(self.access.current_user_id(), "Recovery point added", form["name"])
        return self._back("Recovery point added. Verify it to make it selectable.")

    def toggle_verify(self, point_id):
        point = next((p for p in self._points() if p["id"] == point_id), None)
        if not point:
            abort(404)

        overrides = dict(SampleData.get_state("rp_verified", {}))
        overrides[str(point_id)] = not point["verified"]
        SampleData.set_state("rp_verified", overrides)

        state = "verified" if overrides[str(point_id)] else "unverified"
        SampleData.log_action(self.access.current_user_id(), f"Recovery point {state}", point["name"])
        return self._back(f"{point['name']} is now {state}.")

    def schedule_handover(self):
        try:
            point_id = int(request.form.get("point_id", 0))
        except ValueError:
            point_id = 0
        point = next((p for p in self._points() if p["id"] == point_id and p["verified"]), None)
        if not point:                                   # only VERIFIED points can be selected
            return self._back("Please choose a verified recovery point.", "error")

        # TODO (Sunday): save the handover booking in MySQL
        handovers = list(SampleData.get_state("rp_handovers", []))
        handovers.append({"id": len(handovers) + 1, "claim": request.form.get("claim_id"),
                          "point": point["name"], "when": request.form.get("when", ""), "status": "Scheduled"})
        SampleData.set_state("rp_handovers", handovers)
        return self._back("Handover scheduled.")

    def confirm_handover(self, handover_id):
        handovers = list(SampleData.get_state("rp_handovers", []))
        handover = next((h for h in handovers if h["id"] == handover_id), None)
        if not handover:
            abort(404)

        handover["status"] = "Completed"
        SampleData.set_state("rp_handovers", handovers)
        SampleData.log_action(self.access.current_user_id(), "Handover confirmed",
                              f"#{handover['id']} {handover['claim']}")
        return self._back("Handover confirmed as completed.")