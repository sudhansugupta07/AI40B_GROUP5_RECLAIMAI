class MatchExplainer:
    """Story 19: tells the owner WHY two reports were matched, in plain words, with each factor's own score.
    It is built from the stored scores every time it is shown, so it is always current after a recalculation."""

    @staticmethod
    def _level(score):
        return "strong" if score >= 80 else "partial" if score >= 50 else "weak"

    @classmethod
    def explain(cls, result, lost, found):
        f, notes = result["factors"], result["notes"]
        rows = []

        same = lost["category"].lower() == found["category"].lower()
        rows.append({"name": "Category", "score": f["Category"],
                     "text": f"Both reports are in the same category ({found['category']})." if same
                     else f"The categories differ: yours is {lost['category']}, the found item is {found['category']}."})

        pairs = result.get("semantic_pairs") or []
        if result.get("degraded"):
            text = "The description is not in English, so only exact words could be compared."
        elif pairs:
            text = "Different words, same meaning: " + ", ".join(f"'{a}' and '{b}'" for a, b in pairs) + "."
        elif f["Description"] >= 70:
            text = "The two descriptions use many of the same words."
        elif f["Description"] >= 40:
            text = "The descriptions share some words but also differ."
        else:
            text = "The descriptions have very little in common."
        rows.append({"name": "Description", "score": f["Description"], "text": text})

        rows.append({"name": "Location", "score": f["Location"], "text": notes["Location"] + "."})
        rows.append({"name": "Time", "score": f["Time"], "text": notes["Time"] + "."})

        if result.get("image_score") is not None:
            level = {"strong": "look very alike", "partial": "look somewhat alike", "weak": "look different"}[cls._level(result["image_score"])]
            note = " They are near-identical, so this is a high-confidence candidate." if result.get("image_near_identical") else ""
            rows.append({"name": "Photo", "score": result["image_score"], "text": f"The photos {level}.{note}"})
        else:
            rows.append({"name": "Photo", "score": None, "text": "One or both reports have no photo, so photos were not used."})

        scored = sorted((r for r in rows if r["score"] is not None), key=lambda r: r["score"], reverse=True)
        best = [r["name"].lower() for r in scored[:2] if r["score"] >= 60]
        total = result["total"]
        if total >= 80:
            lead = "This is a strong match"
        elif total >= 60:
            lead = "This is a likely match"
        else:
            lead = "This is a possible match"
        summary = f"{lead} ({total}%)" + (f", mostly because of the {' and '.join(best)}." if best else ", but no single factor stands out.")
        for row in rows:
            row["level"] = cls._level(row["score"]) if row["score"] is not None else "none"
        return {"summary": summary, "factors": rows}
