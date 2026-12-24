import random
from flask import render_template, request, redirect, url_for, flash, abort, session
from app.controllers.claim_workflow import ClaimWorkflow
from app.controllers.ownership_controller import OwnershipController
from app.models.claim_model import ClaimModel
from app.models.found_report_model import FoundReportModel

# same order as the owner's three questions
QUESTIONS = ["Do you see any unique marks, stickers or damage on it? Describe them.",
             "What colour, brand and type is the item?",
             "Where exactly did you find it?"]


def finder_check(claim_id):
    """The finder answers two random questions; they are compared with the owner's answers."""
    claim = ClaimModel.find(claim_id)
    found = claim and FoundReportModel.find(claim["found_report_id"])
    if not found or found["user_id"] != session.get("user_id"):
        abort(404)
    if claim["stage"] != "Submitted":
        flash("This claim has already been checked.")
        return redirect(url_for("recovery.index"))
    picked = random.Random(claim_id).sample(range(3), 2)     # stable for one claim
    if request.method == "POST":
        owner = [a["answer"] for a in ClaimModel.answers(claim_id)]
        answers = [request.form.get(f"q{i}", "").strip() for i in picked]
        if all(answers):
            score = round(sum(OwnershipController._similarity(a, owner[i]) for a, i in zip(answers, picked)) * 50)
            ClaimModel.log_stage(claim_id, "Submitted", found["user_id"], f"Finder's answers matched {score}%")
            if score >= 50 and claim["verification_confidence"] >= 40:      # both agree: no staff needed
                for stage in ("Under Review", "Verification", "Approved"):
                    ClaimWorkflow.advance(claim_id, stage, found["user_id"])
                flash("Details match. The chat is open: agree a recovery point and time.")
                return redirect(url_for("recovery.index"))
            flash("Thank you. The answers need a closer look, so staff will review this claim.")
            return redirect(url_for("auth.dashboard"))
        flash("Please answer both questions.", "error")
    return render_template("finder_check.html", picked=picked, questions=QUESTIONS)