import secrets
from datetime import datetime
from flask import render_template, request, redirect, url_for, flash, session


class ClassificationController:

    CATEGORIES = [
        "Bag or backpack", "Phone or electronics", "Wallet or cards", "Keys",
        "Clothing", "Documents or ID", "Jewellery or watch", "Books or stationery", "Other",
    ]

    RECOVERY_POINTS = ["Reception", "Library", "Main Gate", "Admin Office", "Canteen"]

    CUSTODY = {
        "personal": "Held personally by the finder",
        "recovery_point": "Dropped at a recovery point",
    }

    # ---------- helpers ----------

    def _new_reference(self):
        # Example: FND-20261207-K7QX2
        stamp = datetime.now().strftime("%Y%m%d")
        suffix = "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(5))
        return f"FND-{stamp}-{suffix}"

    def _validate(self, form):
        """Returns (errors dict, parsed found_at datetime or None)."""
        errors = {}
        found_at = None

        if form["category"] not in self.CATEGORIES:
            errors["category"] = "Choose a category."

        if len(form["description"]) < 10:
            errors["description"] = "Describe the item in at least 10 characters."
        elif len(form["description"]) > 500:
            errors["description"] = "Keep the description under 500 characters."

        if not form["location"]:
            errors["location"] = "Enter where you found the item."

        try:
            found_at = datetime.strptime(form["found_at"], "%Y-%m-%dT%H:%M")
            if found_at > datetime.now():
                errors["found_at"] = "The date and time found cannot be in the future."
        except ValueError:
            errors["found_at"] = "Enter the date and time you found the item."

        if form["custody"] not in self.CUSTODY:
            errors["custody"] = "Say whether you are holding the item or dropped it off."
        elif form["custody"] == "recovery_point" and form["recovery_point"] not in self.RECOVERY_POINTS:
            errors["recovery_point"] = "Choose which recovery point you dropped it at."

        return errors, found_at

    def _render_form(self, form, errors):
        return render_template(
            "classification.html",
            form=form,
            errors=errors,
            categories=self.CATEGORIES,
            recovery_points=self.RECOVERY_POINTS,
            now_value=datetime.now().strftime("%Y-%m-%dT%H:%M"),
        )

    # ---------- actions ----------

    def index(self):
        empty_form = {"category": "", "description": "", "location": "",
                      "found_at": "", "custody": "", "recovery_point": ""}
        return self._render_form(empty_form, {})

    def submit(self):
        form = {
            "category": request.form.get("category", "").strip(),
            "description": request.form.get("description", "").strip(),
            "location": request.form.get("location", "").strip(),
            "found_at": request.form.get("found_at", "").strip(),
            "custody": request.form.get("custody", "").strip(),
            "recovery_point": request.form.get("recovery_point", "").strip(),
        }

        errors, found_at = self._validate(form)
        if errors:
            flash("Please fix the highlighted fields.", "error")
            return self._render_form(form, errors)

        reference = self._new_reference()
        report = {
            "reference": reference,
            "category": form["category"],
            "description": form["description"],
            "location": form["location"],
            "found_at": found_at.strftime("%d %b %Y, %I:%M %p"),
            "custody": self.CUSTODY[form["custody"]],
            "recovery_point": form["recovery_point"] if form["custody"] == "recovery_point" else "",
            "submitted_at": datetime.now().strftime("%d %b %Y, %I:%M %p"),
        }

        # TODO (Sunday): save the report to the database and add it to the real matching queue
        reports = session.get("found_reports", [])
        reports.append(report)
        session["found_reports"] = reports

        queue = session.get("match_queue", [])
        queue.append({"reference": reference, "status": "queued"})
        session["match_queue"] = queue

        return redirect(url_for("classification.confirmation", reference=reference))

    def confirmation(self, reference):
        report = next(
            (r for r in session.get("found_reports", []) if r["reference"] == reference),
            None,
        )
        if not report:
            flash("That report was not found. Submit a found report first.", "error")
            return redirect(url_for("classification.index"))

        return render_template("classification_confirmation.html", report=report)