from datetime import datetime
from difflib import SequenceMatcher
from flask import render_template, request, redirect, url_for, flash
from app.controllers.sample_data import REPORTS, NEARBY_AREAS, get_state, set_state
from app.controllers.roles_controller import current_user_id, current_role

WEIGHTS = {"Category": 0.20, "Description": 0.30, "Location": 0.25, "Time": 0.25}   # admin-configurable later
DEFAULT_THRESHOLD = 55


def _text_sim(a, b):
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def _location_sim(a, b):
    ta, tb = set(a.lower().replace(",", " ").split()), set(b.lower().replace(",", " ").split())
    if any(ta & g and tb & g for g in NEARBY_AREAS):
        return 0.85                                                  # same named area
    return _text_sim(a, b)


def _gap_hours(a, b):
    f = "%Y-%m-%d %H:%M"
    return abs((datetime.strptime(a, f) - datetime.strptime(b, f)).total_seconds()) / 3600


def score(lost, found):
    gap = _gap_hours(lost["when"], found["when"])
    factors = {"Category": 1.0 if lost["category"] == found["category"] else 0.0,
               "Description": _text_sim(lost["description"], found["description"]),
               "Location": _location_sim(lost["location"], found["location"]),
               "Time": max(0.0, 1 - gap / 72)}                       # bigger gap -> lower score
    total = round(sum(WEIGHTS[k] * v for k, v in factors.items()) * 100)
    return total, {k: round(v * 100) for k, v in factors.items()}, round(gap, 1)


def run_matching(threshold):
    uid, role = current_user_id(), current_role()
    lost = [r for r in REPORTS if r["type"] == "lost" and (role in ("admin", "staff") or r["user_id"] == uid)]
    found = [r for r in REPORTS if r["type"] == "found"]
    out = []
    for l in lost:
        ranked = []
        for f in found:
            total, factors, gap = score(l, f)
            if total >= threshold:                                   # only above relevance threshold
                ranked.append({"found": f, "score": total, "factors": factors, "gap": gap})
        out.append({"lost": l, "matches": sorted(ranked, key=lambda m: m["score"], reverse=True)})
    return out


def index():
    threshold = get_state("match_threshold", DEFAULT_THRESHOLD)
    return render_template("matching.html", groups=run_matching(threshold), threshold=threshold, weights=WEIGHTS)


def rematch():
    """Manual re-match button + configurable threshold."""
    try:
        th = max(10, min(95, int(request.form.get("threshold", DEFAULT_THRESHOLD))))
    except ValueError:
        th = DEFAULT_THRESHOLD
    set_state("match_threshold", th)
    total = sum(len(g["matches"]) for g in run_matching(th))
    flash(f"Re-match complete: {total} match(es) above {th}%.")
    return redirect(url_for("matching.index"))