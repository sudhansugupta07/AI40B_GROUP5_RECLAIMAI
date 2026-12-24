from flask import render_template, request, Response, current_app
from app.controllers.analytics_service import AnalyticsService
from app.controllers.geocode_service import GeocodeService
from app.controllers.report_helpers import ReportHelpers
from app.controllers.roles_controller import AccessControl
from app.models.audit_log_model import AuditLogModel


class AnalyticsController:
    """Story 29: recovery analytics for staff and admins - charts, a heatmap and a CSV export."""

    def __init__(self):
        self.access = AccessControl()

    @staticmethod
    def _filters():
        return {"date_from": request.args.get("date_from", ""), "date_to": request.args.get("date_to", ""),
                "category": request.args.get("category", "")}

    def index(self):
        GeocodeService.fill_missing(limit=4)
        filters = self._filters()
        data = AnalyticsService.summary(filters["date_from"] or None, filters["date_to"] or None, filters["category"] or None)
        return render_template("analytics.html", data=data, filters=filters, categories=ReportHelpers.CATEGORIES,
                               centre=current_app.config.get("DEFAULT_MAP_CENTER", (27.7172, 85.3240)),
                               tiles=current_app.config.get("MAP_TILE_URL", "https://tile.openstreetmap.org/{z}/{x}/{y}.png"))

    def export(self):
        filters = self._filters()
        csv_text = AnalyticsService.export_csv(filters["date_from"] or None, filters["date_to"] or None, filters["category"] or None)
        AuditLogModel.log(self.access.current_user_id(), "Analytics exported", "lost reports CSV")
        return Response(csv_text, mimetype="text/csv",
                        headers={"Content-Disposition": "attachment; filename=reclaimai-lost-reports.csv"})