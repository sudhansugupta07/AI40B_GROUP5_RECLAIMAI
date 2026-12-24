from flask import render_template, request, redirect, url_for, flash
from app.controllers.match_explainer import MatchExplainer
from app.controllers.match_scorer import MatchScorer
from app.controllers.roles_controller import AccessControl
from app.controllers.sample_data import SampleData
from app.models.audit_log_model import AuditLogModel
from app.models.match_models import MatchResultModel, MatchSettingsModel
from app.models.report_model import ReportModel
from app.models.support_models import DismissalModel


class MatchingController:
    """Lost-found matching. The score is a weighted mix of four factors (see MatchScorer) and every match is
    stored with its factor scores. Administrators can change the weights, radius and time window."""

    STORE_FROM = 30             # matches scoring at least this are saved in the match_results table

    def __init__(self):
        self.access = AccessControl()

    # ---------- helpers ----------

    def score(self, lost, found):
        """Compatibility helper: (total 0-100, per-factor scores, time gap in hours)."""
        result = MatchScorer().compute(lost, found)
        return result["total"], result["factors"], result["gap_hours"]

    def run_matching(self, threshold):
        scorer = MatchScorer()
        reports = ReportModel.all_reports(exclude_removed=True, open_only=True)
        user_id, role = self.access.current_user_id(), self.access.current_role()
        lost_reports = [r for r in reports if r["type"] == "lost"
                        and (role in ("admin", "staff") or r["user_id"] == user_id)]
        found_reports = [r for r in reports if r["type"] == "found"]

        groups, to_store = [], []
        dismissed = DismissalModel.for_user(user_id)
        for lost in lost_reports:
            ranked = []
            for found in found_reports:
                if (lost["raw_id"], found["raw_id"]) in dismissed:       # the owner said "not a match"
                    continue
                result = scorer.compute(lost, found)
                if result["total"] >= self.STORE_FROM:
                    to_store.append(MatchResultModel.row(lost["raw_id"], found["raw_id"], result))
                if result["total"] >= threshold:         # only matches above the relevance threshold
                    ranked.append({"found": found, "score": result["total"], "factors": result["factors"],
                                   "gap": result["gap_hours"], "distance": result["distance_km"],
                                   "notes": result["notes"], "result": result,
                                   "explanation": MatchExplainer.explain(result, lost, found)})
            groups.append({"lost": lost, "matches": sorted(ranked, key=lambda m: m["score"], reverse=True)})
        MatchResultModel.save_many(to_store)             # factor scores are saved beside the final score
        return groups, scorer

    # ---------- actions ----------

    def index(self):
        default = int(MatchSettingsModel.load()["default_threshold"])
        threshold = SampleData.get_state("match_threshold", default)
        groups, scorer = self.run_matching(threshold)
        return render_template("matching.html", groups=groups, threshold=threshold, weights=scorer.weights,
                               settings=scorer.settings, is_admin=self.access.current_role() == "admin")

    def rematch(self):
        """Manual re-match button with a configurable threshold."""
        default = int(MatchSettingsModel.load()["default_threshold"])
        try:
            threshold = max(10, min(95, int(request.form.get("threshold", default))))
        except ValueError:
            threshold = default
        SampleData.set_state("match_threshold", threshold)

        groups, _ = self.run_matching(threshold)
        flash(f"Re-match complete: {sum(len(g['matches']) for g in groups)} match(es) above {threshold}%.")
        return redirect(url_for("matching.index"))

    def dismiss(self):
        """'Not a match': hide this suggestion for the current user."""
        lost_id, found_id = request.form.get("lost_id", type=int), request.form.get("found_id", type=int)
        if lost_id and found_id:
            DismissalModel.dismiss(self.access.current_user_id(), lost_id, found_id)
            flash("Got it. That item will not be suggested again.")
        return redirect(url_for("ai_match.index"))

    def settings(self):
        return render_template("match_settings.html", s=MatchSettingsModel.load(),
                               max_weight=MatchSettingsModel.MAX_SINGLE_WEIGHT, errors=[])

    def save_settings(self):
        names = ("weight_category", "weight_description", "weight_location", "weight_time",
                 "radius_km", "location_boost", "time_window_hours", "default_threshold", "weight_image")
        values, errors = {}, []
        current = MatchSettingsModel.load()
        for name in names:
            try:
                values[name] = float(request.form.get(name, current[name] if name == "weight_image" else ""))
            except ValueError:
                errors.append(f"{name.replace('_', ' ').capitalize()} must be a number.")
        if not errors:
            weights = [values[n] for n in names[:4]]
            if round(sum(weights)) != 100:
                errors.append(f"The four weights must add up to 100% (they add up to {sum(weights):g}%).")
            if any(w < 5 or w > MatchSettingsModel.MAX_SINGLE_WEIGHT for w in weights):
                errors.append(f"Each weight must be between 5% and {MatchSettingsModel.MAX_SINGLE_WEIGHT}%, so no single factor can decide a match alone.")
            if not 0.1 <= values["radius_km"] <= 50:
                errors.append("The radius must be between 0.1 and 50 km.")
            if not 0 <= values["location_boost"] <= 50:
                errors.append("The location boost must be between 0 and 50.")
            if not 0 <= values["weight_image"] <= 30:
                errors.append("The photo share must be between 0 and 30.")
            if not 6 <= values["time_window_hours"] <= 720:
                errors.append("The time window must be between 6 and 720 hours.")
            if not 10 <= values["default_threshold"] <= 95:
                errors.append("The default threshold must be between 10 and 95.")
        if errors:
            return render_template("match_settings.html", s={**MatchSettingsModel.load(), **values},
                                   max_weight=MatchSettingsModel.MAX_SINGLE_WEIGHT, errors=errors), 400

        MatchSettingsModel.save(values)
        AuditLogModel.log(self.access.current_user_id(), "Match settings changed",
                          ", ".join(f"{n.replace('weight_', '')} {values[n]:g}" for n in names[:4]))
        flash("Match settings saved. New scores use them straight away.")
        return redirect(url_for("matching.settings"))