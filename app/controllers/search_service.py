import math
import re
from datetime import datetime, timedelta
from app.controllers.attribute_extraction_controller import AttributeExtractionController
from app.controllers.classifier_service import CategoryClassifier
from app.controllers.geocode_service import GeocodeService
from app.controllers.report_helpers import ReportHelpers
from app.controllers.semantic_service import SemanticMatcher
from app.models.report_model import ReportModel


class SearchService:
    """Stories 15 and 16: natural-phrase search ("black Samsung phone near library") plus combinable filters,
    sorted by relevance, date or distance."""

    PLACE_WORDS = {"near", "at", "in", "around", "by", "inside"}
    KIND_WORDS = {"lost": "lost", "missing": "lost", "found": "found"}
    STOP = SemanticMatcher.STOP | {"near", "around", "inside", "the", "my", "an", "a", "of", "in", "at", "by", "on", "is", "to"}

    # ---------- reading the phrase ----------

    @classmethod
    def parse(cls, phrase):
        words = re.findall(r"[a-z0-9]+", (phrase or "").lower())
        colours = set(AttributeExtractionController.COLOURS) | set(AttributeExtractionController.COLOUR_ALIASES)
        brands = set(AttributeExtractionController.BRANDS)
        out = {"colour": None, "brand": None, "kind": None, "place": [], "keywords": [], "category": None}
        in_place = False
        for w in words:
            if w in cls.PLACE_WORDS:
                in_place = True
                continue
            if w in cls.KIND_WORDS:
                out["kind"] = cls.KIND_WORDS[w]
            elif in_place and w not in cls.STOP:
                out["place"].append(w)
            elif w in colours and not out["colour"]:
                out["colour"] = AttributeExtractionController.COLOUR_ALIASES.get(w, w)
            elif w in brands and not out["brand"]:
                out["brand"] = w
            elif w not in cls.STOP and len(w) >= 3:
                out["keywords"].append(w)
        guess = CategoryClassifier.suggest(" ".join(out["keywords"]))
        if guess["confidence"] >= 40:
            out["category"] = guess["category"]
        return out

    # ---------- the search ----------

    @staticmethod
    def _km(lat1, lng1, lat2, lng2):
        p1, p2 = math.radians(lat1), math.radians(lat2)
        a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lng2 - lng1) / 2) ** 2
        return 6371 * 2 * math.asin(math.sqrt(a))

    @classmethod
    def facets(cls, reports):
        def uniq(key):
            return sorted({(r[key] or "").strip() for r in reports if (r[key] or "").strip()})
        return {"categories": uniq("category"), "colours": [c.title() for c in uniq("colour")],
                "brands": [b.title() for b in uniq("brand")],
                "locations": sorted({cls._place(r["location"]) for r in reports if r["location"]})}

    @staticmethod
    def _place(text):
        return (text or "").split(",")[0].strip().title()[:30]

    @classmethod
    def search(cls, phrase="", filters=None, sort="relevance", user_point=None):
        filters = filters or {}
        parsed = cls.parse(phrase)
        semantic = SemanticMatcher()
        reports = [r for r in ReportModel.all_reports(exclude_removed=True) if r["status"] in ("open", "claimed", "recovered")]
        facets = cls.facets(reports)
        now = datetime.now()
        kind = {"lost": "lost", "found": "found"}.get((filters.get("status") or parsed["kind"] or "").lower())

        results = []
        for r in reports:
            if kind and r["type"] != kind:
                continue
            if filters.get("category") and r["category"] != filters["category"]:
                continue
            colour, brand = (r["colour"] or "").lower(), (r["brand"] or "").lower()
            if filters.get("colour") and colour != filters["colour"].lower():
                continue
            if filters.get("brand") and brand != filters["brand"].lower():
                continue
            if filters.get("location") and filters["location"].lower() not in r["location"].lower():
                continue
            happened = datetime.strptime(r["when"], "%Y-%m-%d %H:%M")
            if filters.get("date") == "recent" and happened < now - timedelta(days=7):
                continue
            if filters.get("date") == "older" and happened >= now - timedelta(days=7):
                continue
            if filters.get("date_from") and happened.date() < datetime.strptime(filters["date_from"], "%Y-%m-%d").date():
                continue
            if filters.get("date_to") and happened.date() > datetime.strptime(filters["date_to"], "%Y-%m-%d").date():
                continue

            relevance = 100.0
            if phrase.strip():
                text = f"{r['category']} {r['description']} {r['location']} {r['colour'] or ''} {r['brand'] or ''}".lower()
                wanted, got = 0.0, 0.0
                for word in parsed["keywords"]:
                    wanted += 1
                    if word in text:
                        got += 1
                    elif any(semantic.related(word, t) for t in SemanticMatcher.tokens(text)):
                        got += 0.7                      # same meaning, different word
                for label, value, have in (("colour", parsed["colour"], colour), ("brand", parsed["brand"], brand)):
                    if value:
                        wanted += 1
                        got += 1 if value == have or value in text else 0
                if parsed["place"]:
                    wanted += 1
                    area = GeocodeService.from_areas(" ".join(parsed["place"]))
                    here = GeocodeService.from_areas(r["location"])
                    if any(p in r["location"].lower() for p in parsed["place"]) or (area and here and area == here):
                        got += 1
                if parsed["category"] and not filters.get("category"):
                    wanted += 1
                    got += 1 if r["category"] == parsed["category"] else 0
                relevance = round(100 * got / wanted) if wanted else 100
                if wanted and got == 0:
                    continue

            distance = None
            if user_point and r["lat"] is not None:
                distance = round(cls._km(user_point[0], user_point[1], r["lat"], r["lng"]), 1)
            results.append({"ref": ("LR-" if r["type"] == "lost" else "FR-") + str(r["raw_id"]), "kind": r["type"],
                            "id": r["raw_id"], "category": r["category"], "description": r["description"],
                            "location": r["location"], "date": happened.strftime("%d %b %Y"), "when": r["when"],
                            "status": r["status"], "colour": r["colour"], "brand": r["brand"], "relevance": relevance,
                            "distance_km": distance, "image": r["image"], "lat": r["lat"], "lng": r["lng"],
                            "title": (r["description"].split(".")[0][:60] or r["category"])})
        if sort == "date":
            results.sort(key=lambda i: i["when"], reverse=True)
        elif sort == "distance":
            results.sort(key=lambda i: (i["distance_km"] is None, i["distance_km"] or 0))
        else:
            results.sort(key=lambda i: (i["relevance"], i["when"]), reverse=True)
        return {"items": results, "facets": facets, "parsed": parsed}
