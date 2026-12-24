import math
from datetime import datetime
from difflib import SequenceMatcher
from app.controllers.image_similarity import ImageSimilarity
from app.controllers.semantic_service import SemanticMatcher
from app.models.match_models import AreaModel, MatchSettingsModel

TIME_FORMAT = "%Y-%m-%d %H:%M"


class MatchScorer:
    """Sprint 4 - multi-factor match score (stories 4.5, 3.4 and 3.5).

    Four independent factors (category, description, location, time) are mixed with weights an administrator can
    change. Each weight is limited to 40%, so no single factor can produce a high-confidence match on its own.
    Create one scorer per request: it reads the current weights and place list from MySQL once.
    """

    FACTORS = ("Category", "Description", "Location", "Time")

    def __init__(self):
        self.settings = MatchSettingsModel.load()
        total = sum(self.settings[f"weight_{name.lower()}"] for name in self.FACTORS) or 100
        self.weights = {name: self.settings[f"weight_{name.lower()}"] / total for name in self.FACTORS}
        self.areas = AreaModel.all_areas()
        self.semantic = SemanticMatcher()

    # ---------- location (story 3.4) ----------

    def _find_area(self, text):
        """The named place (from the areas table) whose keyword appears in the report's location text."""
        text, best = text.lower(), None
        for area in self.areas:
            for word in area["words"]:
                if word in text and (best is None or len(word) > best[0]):
                    best = (len(word), area)
        return best[1] if best else None

    @staticmethod
    def _haversine_km(lat1, lng1, lat2, lng2):
        p1, p2 = math.radians(lat1), math.radians(lat2)
        a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lng2 - lng1) / 2) ** 2
        return 6371 * 2 * math.asin(math.sqrt(a))

    def _location(self, lost_text, found_text):
        """Returns (score 0-1, distance in km or None, note)."""
        first, second = self._find_area(lost_text), self._find_area(found_text)
        if first and second:
            distance = 0.0 if first is second else self._haversine_km(first["lat"], first["lng"], second["lat"], second["lng"])
            radius = self.settings["radius_km"]
            score = max(0.0, 1 - distance / (radius * 4))
            if distance <= radius:                                   # inside the radius: location-match boost
                score = min(1.0, score + self.settings["location_boost"] / 100)
                note = f"About {distance:.1f} km apart, inside the {radius:g} km radius"
            else:
                note = f"About {distance:.1f} km apart, outside the {radius:g} km radius"
            if first is second:
                note = f"Both places are in the same area ({first['name']})"
            return score, round(distance, 2), note
        # no coordinates for one of the places: compare the place names instead
        similarity = SequenceMatcher(None, lost_text.lower(), found_text.lower()).ratio()
        return similarity, None, "Exact distance unknown, so the place names were compared"

    # ---------- time (story 3.5) ----------

    def _time(self, lost_when, found_when):
        """Returns (score 0-1, gap in hours, note). A date with no time of day (00:00) counts as approximate."""
        lost, found = datetime.strptime(lost_when, TIME_FORMAT), datetime.strptime(found_when, TIME_FORMAT)
        window = self.settings["time_window_hours"]
        if (lost.hour, lost.minute) == (0, 0) or (found.hour, found.minute) == (0, 0):
            days = (found.date() - lost.date()).days
            gap = abs(days) * 24
            if days < 0:
                return 0.1, gap, f"Approximate dates: found {abs(days)} day(s) before it was lost"
            return max(0.0, 1 - max(0, gap - 24) / window), gap, f"Approximate dates: found about {days} day(s) after it was lost"
        hours = (found - lost).total_seconds() / 3600
        if hours < -2:
            return 0.1, round(abs(hours), 1), f"Found {abs(hours):.1f} hours before it was reported lost, which is unlikely"
        gap = abs(hours)
        note = f"Found {gap:.1f} hours after it was lost"
        if gap > window:
            note += f", longer than the {window:g} hour window"
        return max(0.0, 1 - gap / window), round(gap, 1), note

    # ---------- the combined score (story 4.5) ----------

    def compute(self, lost, found):
        """lost / found: dicts with category, description, location and when ('YYYY-MM-DD HH:MM')."""
        location, distance, location_note = self._location(lost["location"], found["location"])
        time, gap, time_note = self._time(lost["when"], found["when"])
        # description: 40% plain keywords + 60% meaning ("bag" ~ "backpack"); non-English text falls back to keywords
        description, keyword, meaning, pairs, degraded = self.semantic.description_score(lost["description"], found["description"])
        factors = {
            "Category": 1.0 if lost["category"].lower() == found["category"].lower() else 0.0,
            "Description": description,
            "Location": location,
            "Time": time,
        }
        total = sum(self.weights[name] * value for name, value in factors.items()) * 100

        # photo similarity is an optional extra: reports without a photo are left out of image scoring only
        image = ImageSimilarity.similarity(lost.get("image"), found.get("image"))
        image_share = self.settings.get("weight_image", 0) / 100
        if image is not None and image_share:
            total = (1 - image_share) * total + image_share * image
        return {"total": round(total), "factors": {name: round(value * 100) for name, value in factors.items()},
                "gap_hours": gap, "distance_km": distance,
                "notes": {"Location": location_note, "Time": time_note},
                "keyword_score": round(keyword * 100), "semantic_score": None if meaning is None else round(meaning * 100),
                "semantic_pairs": pairs, "degraded": degraded,
                "image_score": image, "image_near_identical": image is not None and image >= 90}
