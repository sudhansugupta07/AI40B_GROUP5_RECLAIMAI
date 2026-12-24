import csv
import io
from datetime import datetime
from app.database import Database
from app.models.match_models import AreaModel


class AnalyticsService:
    """Story 29: statistics and a heatmap of lost-item activity. All numbers come straight from MySQL."""

    @staticmethod
    def _where(date_from, date_to, category):
        clauses, params = ["status <> 'draft'", "removed = 0"], []
        if date_from:
            clauses.append("lost_at >= %s"); params.append(date_from)
        if date_to:
            clauses.append("lost_at < DATE_ADD(%s, INTERVAL 1 DAY)"); params.append(date_to)
        if category:
            clauses.append("category = %s"); params.append(category)
        return " AND ".join(clauses), tuple(params)

    @classmethod
    def _place_name(cls, text, areas):
        """Group 'Library, 2nd floor' and 'near the library' under one place name."""
        low = (text or "").lower()
        for area in areas:
            if any(word in low for word in area["words"]):
                return area["name"]
        return (text or "Unknown").strip().title()[:40] or "Unknown"

    @classmethod
    def summary(cls, date_from=None, date_to=None, category=None):
        where, params = cls._where(date_from, date_to, category)
        lost = Database.fetch_all(f"SELECT id, category, location, status, lat, lng, lost_at FROM lost_reports WHERE {where}", params)
        found_total = Database.fetch_one("SELECT COUNT(*) AS n FROM found_reports WHERE removed = 0")["n"]
        recovered = sum(1 for r in lost if r["status"] == "recovered")
        areas = AreaModel.all_areas()

        by_category, by_place = {}, {}
        for row in lost:
            by_category[row["category"]] = by_category.get(row["category"], 0) + 1
            place = cls._place_name(row["location"], areas)
            by_place[place] = by_place.get(place, 0) + 1
        top = lambda d, n=6: sorted(d.items(), key=lambda kv: kv[1], reverse=True)[:n]
        heat = [[float(r["lat"]), float(r["lng"]), 1] for r in lost if r["lat"] is not None]
        return {"total_lost": len(lost), "total_found": found_total, "recovered": recovered,
                "recovery_rate": round(100 * recovered / len(lost)) if lost else 0,
                "categories": top(by_category), "places": top(by_place), "heat": heat,
                "unplotted": sum(1 for r in lost if r["lat"] is None)}

    @classmethod
    def export_csv(cls, date_from=None, date_to=None, category=None):
        where, params = cls._where(date_from, date_to, category)
        rows = Database.fetch_all(
            f"SELECT CONCAT('LR-', id) AS reference, category, location, lat, lng, status, lost_at, created_at "
            f"FROM lost_reports WHERE {where} ORDER BY lost_at DESC", params)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(["Reference", "Category", "Location", "Latitude", "Longitude", "Status", "Lost at", "Reported at"])
        for r in rows:
            writer.writerow([r["reference"], r["category"], r["location"], r["lat"] or "", r["lng"] or "", r["status"],
                             r["lost_at"].strftime("%Y-%m-%d %H:%M"), r["created_at"].strftime("%Y-%m-%d %H:%M")])
        return out.getvalue()
