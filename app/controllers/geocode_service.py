import time
from app.controllers import external_api
from app.database import Database
from app.models.match_models import AreaModel
from app.models.support_models import GeocodeCacheModel
from flask import current_app


class GeocodeService:
    """Turns a place name into coordinates. Order: our own place list, then the saved answers, then the free
    OpenStreetMap Nominatim API (every answer is saved, so a place is only ever looked up once)."""

    _last_call = 0.0                     # Nominatim allows 1 request per second
    TABLES = {"lost": "lost_reports", "found": "found_reports"}

    @staticmethod
    def _clean(text):
        return " ".join((text or "").lower().split())[:200]

    @classmethod
    def from_areas(cls, text):
        text = cls._clean(text)
        best = None
        for area in AreaModel.all_areas():
            for word in area["words"]:
                if word in text and (best is None or len(word) > best[0]):
                    best = (len(word), area)
        return (best[1]["lat"], best[1]["lng"]) if best else None

    @classmethod
    def from_nominatim(cls, text):
        query = cls._clean(text)
        cached = GeocodeCacheModel.get(query)
        if cached is not None:
            return (float(cached["lat"]), float(cached["lng"])) if cached["found"] else None
        wait = 1.1 - (time.time() - cls._last_call)
        if wait > 0 and cls._last_call:
            time.sleep(wait)
        cls._last_call = time.time()
        centre = current_app.config.get("DEFAULT_MAP_CENTER", (27.7172, 85.3240))
        data = external_api.get_json(current_app.config.get("NOMINATIM_URL", "https://nominatim.openstreetmap.org/search"), {
            "q": f"{query}, Nepal", "format": "json", "limit": 1, "countrycodes": "np",
            "viewbox": f"{centre[1] - 0.4},{centre[0] + 0.4},{centre[1] + 0.4},{centre[0] - 0.4}"})
        if data is None:                  # the API was unreachable: do not save, try again another time
            return None
        if data:
            lat, lng = float(data[0]["lat"]), float(data[0]["lon"])
            GeocodeCacheModel.put(query, lat, lng)
            return lat, lng
        GeocodeCacheModel.put(query, None, None)        # the API answered "not found"
        return None

    @classmethod
    def resolve(cls, text, network=True):
        """Returns (lat, lng) or None."""
        if not (text or "").strip():
            return None
        found = cls.from_areas(text)
        if found:
            return found
        cached = GeocodeCacheModel.get(cls._clean(text))
        if cached is not None:
            return (float(cached["lat"]), float(cached["lng"])) if cached["found"] else None
        return cls.from_nominatim(text) if network else None

    @classmethod
    def locate_report(cls, kind, report_id, text, network=True):
        point = cls.resolve(text, network)
        if point:
            Database.execute(f"UPDATE `{cls.TABLES[kind]}` SET lat = %s, lng = %s WHERE id = %s", (point[0], point[1], report_id))
        return point

    @classmethod
    def fill_missing(cls, limit=5, network=True):
        """Give coordinates to a few reports that have none yet (used when the map or analytics page opens)."""
        done = 0
        for kind, table in cls.TABLES.items():
            for row in Database.fetch_all(f"SELECT id, location FROM `{table}` WHERE lat IS NULL LIMIT %s", (limit,)):
                if cls.locate_report(kind, row["id"], row["location"], network):
                    done += 1
        return done