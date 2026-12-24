from datetime import datetime
from flask import render_template, request, jsonify, current_app
from app.controllers.geocode_service import GeocodeService
from app.controllers.report_helpers import ReportHelpers
from app.controllers.roles_controller import AccessControl
from app.models.recovery_point_model import RecoveryPointModel
from app.models.report_model import ReportModel


class MapController:
    """Story 17: lost, found and recovery-point markers on a free OpenStreetMap map (Leaflet)."""

    def __init__(self):
        self.access = AccessControl()

    def index(self):
        centre = current_app.config.get("DEFAULT_MAP_CENTER", (27.7172, 85.3240))
        return render_template("map.html", categories=ReportHelpers.CATEGORIES, centre=centre,
                               tiles=current_app.config.get("MAP_TILE_URL", "https://tile.openstreetmap.org/{z}/{x}/{y}.png"))

    def data(self):
        """JSON for the map. Filters: category, date_from, date_to, show (lost,found,points)."""
        GeocodeService.fill_missing(limit=4)                  # give a few reports coordinates when the map opens
        category = request.args.get("category", "")
        date_from, date_to = request.args.get("date_from", ""), request.args.get("date_to", "")
        show = set((request.args.get("show") or "lost,found,points").split(","))
        user_id = self.access.current_user_id()
        markers = []
        for r in ReportModel.all_reports(exclude_removed=True):
            if r["type"] not in show or r["lat"] is None or r["status"] == "recovered":
                continue
            if category and r["category"] != category:
                continue
            day = r["when"][:10]
            if (date_from and day < date_from) or (date_to and day > date_to):
                continue
            ref = ("LR-" if r["type"] == "lost" else "FR-") + str(r["raw_id"])
            markers.append({"kind": r["type"], "ref": ref, "category": r["category"], "title": r["description"][:70],
                            "location": r["location"], "when": r["when"], "status": r["status"], "lat": r["lat"], "lng": r["lng"],
                            "mine": r["user_id"] == user_id, "image": r["image"],
                            "url": f"/ownership?found_id={r['raw_id']}" if r["type"] == "found" else "/status"})
        points = []
        if "points" in show and not category:
            points = [{"kind": "point", "ref": f"RP-{p['id']}", "title": p["name"], "location": p["address"], "phone": p["phone"],
                       "type": p["type"], "lat": float(p["lat"]), "lng": float(p["lng"])}
                      for p in RecoveryPointModel.verified_points() if p["lat"] is not None]
        return jsonify({"markers": markers, "points": points})