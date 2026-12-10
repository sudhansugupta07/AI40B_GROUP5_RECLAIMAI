from datetime import datetime
from difflib import SequenceMatcher
from itertools import combinations
from flask import render_template, redirect, url_for, flash, request
from app.controllers.sample_data import SampleData
from app.controllers.roles_controller import AccessControl


class DuplicateController:
    """Sprint 3 - Story 1.3 Duplicate report flagging."""

    THRESHOLD = 0.75            # pairs at or above this similarity are flagged
    DECISIONS = {"confirm": "merged", "separate": "separated"}

    def __init__(self):
        self.access = AccessControl()

    # ---------- helpers ----------

    def _text_similarity(self, first, second):
        return SequenceMatcher(None, first.lower(), second.lower()).ratio()

    def _hours_apart(self, first, second):
        fmt = SampleData.TIME_FORMAT
        return abs((datetime.strptime(first, fmt) - datetime.strptime(second, fmt)).total_seconds()) / 3600

    def score_pair(self, first, second):
        """Returns (total 0-100, per-factor scores)."""
        category = 1.0 if first["category"] == second["category"] else 0.0
        description = self._text_similarity(first["description"], second["description"])
        location = self._text_similarity(first["location"], second["location"])
        time = max(0.0, 1 - self._hours_apart(first["when"], second["when"]) / 48)
        total = 0.25 * category + 0.35 * description + 0.20 * location + 0.20 * time
        return round(total * 100), {
            "Category": round(category * 100), "Description": round(description * 100),
            "Location": round(location * 100), "Time": round(time * 100),
        }

    def find_pairs(self):
        # TODO (Sunday): load reports from MySQL instead of sample data
        decisions = SampleData.get_state("dup_decisions", {})
        pairs = []
        for first, second in combinations(SampleData.reports(), 2):
            if first["type"] != second["type"]:
                continue                                  # duplicates are the same kind of report
            total, parts = self.score_pair(first, second)
            if total / 100 >= self.THRESHOLD:
                key = f"{first['id']}~{second['id']}"
                pairs.append({"key": key, "a": first, "b": second, "score": total, "parts": parts,
                              "decision": {"status": decisions.get(key, "pending")}})
        return pairs

    # ---------- actions ----------

    def index(self):
        pairs, user_id = self.find_pairs(), self.access.current_user_id()
        if self.access.current_role() not in ("admin", "staff"):      # users only see their own reports
            pairs = [p for p in pairs if user_id in (p["a"]["user_id"], p["b"]["user_id"])]
        return render_template("duplicates.html", pairs=pairs, role=self.access.current_role(),
                               users=SampleData.USERS)

    def decide(self, key):
        status = self.DECISIONS.get(request.form.get("decision"))
        if not status:
            flash("Invalid action", "error")
            return redirect(url_for("duplicates.index"))

        # TODO (Sunday): save the decision (and link the reports) in MySQL
        decisions = dict(SampleData.get_state("dup_decisions", {}))
        decisions[key] = status
        SampleData.set_state("dup_decisions", decisions)

        SampleData.log_action(self.access.current_user_id(), f"Duplicate {status}", key)
        flash(f"Reports {status}. Linked reports will not send notifications twice.")
        return redirect(url_for("duplicates.index"))