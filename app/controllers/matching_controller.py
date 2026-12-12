from datetime import datetime
from difflib import SequenceMatcher
from flask import render_template, request, redirect, url_for, flash
from app.controllers.sample_data import SampleData
from app.controllers.roles_controller import AccessControl
from app.models.report_model import ReportModel


class MatchingController:
    """Sprint 1 - Story 4.1 Lost-found AI matching.

    The 0-100 score mixes FOUR independent factors, so no single factor can give a high score alone.
    """

    WEIGHTS = {"Category": 0.20, "Description": 0.30, "Location": 0.25, "Time": 0.25}
    DEFAULT_THRESHOLD = 55
    MAX_GAP_HOURS = 72          # a bigger time gap scores 0 for the Time factor

    def __init__(self):
        self.access = AccessControl()

    # ---------- helpers ----------

    def _text_similarity(self, first, second):
        return SequenceMatcher(None, first.lower(), second.lower()).ratio()

    def _location_similarity(self, first, second):
        words_a = set(first.lower().replace(",", " ").split())
        words_b = set(second.lower().replace(",", " ").split())
        for area in SampleData.NEARBY_AREAS:
            if words_a & area and words_b & area:
                return 0.85                      # both places are in the same named area
        return self._text_similarity(first, second)

    def _gap_hours(self, first, second):
        fmt = SampleData.TIME_FORMAT
        return abs((datetime.strptime(first, fmt) - datetime.strptime(second, fmt)).total_seconds()) / 3600

    def score(self, lost, found):
        """Returns (total 0-100, per-factor scores, time gap in hours)."""
        gap = self._gap_hours(lost["when"], found["when"])
        factors = {
            "Category": 1.0 if lost["category"] == found["category"] else 0.0,
            "Description": self._text_similarity(lost["description"], found["description"]),
            "Location": self._location_similarity(lost["location"], found["location"]),
            "Time": max(0.0, 1 - gap / self.MAX_GAP_HOURS),
        }
        total = round(sum(self.WEIGHTS[name] * value for name, value in factors.items()) * 100)
        return total, {name: round(value * 100) for name, value in factors.items()}, round(gap, 1)

    def run_matching(self, threshold):
        reports = ReportModel.all_reports(exclude_removed=True, open_only=True)
        user_id, role = self.access.current_user_id(), self.access.current_role()
        lost_reports = [r for r in reports if r["type"] == "lost"
                        and (role in ("admin", "staff") or r["user_id"] == user_id)]
        found_reports = [r for r in reports if r["type"] == "found"]

        groups = []
        for lost in lost_reports:
            ranked = []
            for found in found_reports:
                total, factors, gap = self.score(lost, found)
                if total >= threshold:           # only matches above the relevance threshold
                    ranked.append({"found": found, "score": total, "factors": factors, "gap": gap})
            groups.append({"lost": lost, "matches": sorted(ranked, key=lambda m: m["score"], reverse=True)})
        return groups

    # ---------- actions ----------

    def index(self):
        threshold = SampleData.get_state("match_threshold", self.DEFAULT_THRESHOLD)
        return render_template("matching.html", groups=self.run_matching(threshold),
                               threshold=threshold, weights=self.WEIGHTS)

    def rematch(self):
        """Manual re-match button with a configurable threshold."""
        try:
            threshold = max(10, min(95, int(request.form.get("threshold", self.DEFAULT_THRESHOLD))))
        except ValueError:
            threshold = self.DEFAULT_THRESHOLD
        SampleData.set_state("match_threshold", threshold)

        total = sum(len(group["matches"]) for group in self.run_matching(threshold))
        flash(f"Re-match complete: {total} match(es) above {threshold}%.")
        return redirect(url_for("matching.index"))