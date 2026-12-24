from flask import render_template, request, jsonify, current_app
from app.controllers.search_service import SearchService


class SearchController:
    """Stories 15 and 16: search page + the JSON endpoint it calls (so results update without reloading)."""

    FILTER_KEYS = ("category", "colour", "brand", "location", "date", "status", "date_from", "date_to")

    def index(self):
        return render_template("search.html", centre=current_app.config.get("DEFAULT_MAP_CENTER", (27.7172, 85.3240)),
                               tiles=current_app.config.get("MAP_TILE_URL", "https://tile.openstreetmap.org/{z}/{x}/{y}.png"))

    def api(self):
        phrase = request.args.get("q", "").strip()[:200]
        filters = {key: request.args.get(key, "").strip() for key in self.FILTER_KEYS if request.args.get(key, "").strip()}
        sort = request.args.get("sort", "relevance")
        sort = sort if sort in ("relevance", "date", "distance") else "relevance"
        try:
            point = (float(request.args["lat"]), float(request.args["lng"])) if "lat" in request.args else \
                tuple(current_app.config.get("DEFAULT_MAP_CENTER", (27.7172, 85.3240)))
        except ValueError:
            point = None
        try:
            found = SearchService.search(phrase, filters, sort, point)
        except ValueError:
            return jsonify({"error": "One of the dates is not valid."}), 400

        applied = [{"key": k, "label": f"{k.replace('_', ' ').capitalize()}: {v}"} for k, v in filters.items()]
        items = found["items"][:100]
        return jsonify({"items": items, "count": len(found["items"]), "facets": found["facets"], "applied": applied,
                        "understood": {k: v for k, v in found["parsed"].items() if v and k != "keywords"},
                        "suggestion": None if items else "No items matched. Try fewer words, remove a filter, or search by category only."})