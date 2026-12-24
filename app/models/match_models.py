from app.database import Database
from app.models.base_model import BaseModel


class MatchSettingsModel(BaseModel):
    """Weights (percent), distance radius, time window... editable by an administrator."""
    table = "match_settings"
    primary_key = "name"
    columns = ("value",)

    DEFAULTS = {"weight_category": 20, "weight_description": 30, "weight_location": 25, "weight_time": 25,
                "radius_km": 2.0, "location_boost": 15, "time_window_hours": 72, "default_threshold": 55,
                "weight_image": 15}                 # photo share, only used when BOTH reports have a photo
    MAX_SINGLE_WEIGHT = 40      # no single factor may carry a match on its own

    @classmethod
    def load(cls):
        settings = dict(cls.DEFAULTS)
        for row in Database.fetch_all("SELECT name, value FROM match_settings"):
            if row["name"] in settings:
                settings[row["name"]] = float(row["value"])
        return settings

    @classmethod
    def save(cls, values):
        Database.execute_many(
            "INSERT INTO match_settings (name, value) VALUES (%s,%s) ON DUPLICATE KEY UPDATE value = VALUES(value)",
            [(name, str(value)) for name, value in values.items() if name in cls.DEFAULTS])


class AreaModel(BaseModel):
    table = "areas"
    columns = ("name", "keywords", "lat", "lng")

    @classmethod
    def all_areas(cls):
        areas = Database.fetch_all("SELECT name, keywords, lat, lng FROM areas")
        for area in areas:
            area["lat"], area["lng"] = float(area["lat"]), float(area["lng"])
            area["words"] = [k.strip().lower() for k in area["keywords"].split(",") if k.strip()]
        return areas


class MatchResultModel(BaseModel):
    table = "match_results"
    columns = ("lost_report_id", "found_report_id", "total", "category_score", "description_score",
               "location_score", "time_score", "distance_km", "gap_hours", "image_score", "semantic_score")

    SQL = ("INSERT INTO match_results (lost_report_id, found_report_id, total, category_score, description_score, "
           "location_score, time_score, distance_km, gap_hours, image_score, semantic_score) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) "
           "ON DUPLICATE KEY UPDATE total = VALUES(total), category_score = VALUES(category_score), "
           "description_score = VALUES(description_score), location_score = VALUES(location_score), "
           "time_score = VALUES(time_score), distance_km = VALUES(distance_km), gap_hours = VALUES(gap_hours), "
           "image_score = VALUES(image_score), semantic_score = VALUES(semantic_score)")

    @classmethod
    def row(cls, lost_id, found_id, result):
        f = result["factors"]
        return (lost_id, found_id, result["total"], f["Category"], f["Description"], f["Location"], f["Time"],
                result["distance_km"], result["gap_hours"], result.get("image_score"), result.get("semantic_score"))

    @classmethod
    def save_many(cls, rows):
        """rows: list of tuples built with row() - the factor scores are stored beside the final score."""
        if rows:
            Database.execute_many(cls.SQL, rows)
