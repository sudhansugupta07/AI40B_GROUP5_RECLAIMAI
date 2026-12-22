from flask import render_template, request, redirect, url_for, flash
from app.controllers.claim_workflow import ClaimWorkflow
from app.controllers.roles_controller import AccessControl
from app.models.claim_model import ClaimModel


class ClaimsController:
    """Sprint 4 - claim review workflow (story 5.4): the owner's live status and the reviewers' queue."""

    def __init__(self):
        self.access = AccessControl()

    @staticmethod
    def _with_history(claims):
        for claim in claims:
            claim["history"] = ClaimModel.history(claim["id"])
        return claims

    def mine(self):
        claims = self._with_history(ClaimModel.for_user(self.access.current_user_id()))
        return render_template("claims.html", claims=claims, stages=ClaimWorkflow.STAGES[:4])

    def review(self):
        stage = request.args.get("stage")
        stage = stage if stage in ClaimWorkflow.STAGES else None
        counts = {s: 0 for s in ClaimWorkflow.STAGES}
        for claim in ClaimModel.review_queue():
            counts[claim["stage"]] += 1
        claims = self._with_history(ClaimModel.review_queue(stage))
        return render_template("claim_review.html", claims=claims, counts=counts, active=stage,
                               stages=ClaimWorkflow.STAGES, next_stage=ClaimWorkflow.NEXT)

    def advance(self, claim_id):
        ok, message = ClaimWorkflow.advance(claim_id, request.form.get("target", ""),
                                            self.access.current_user_id(), request.form.get("reason", ""))
        flash(message, "success" if ok else "error")
        return redirect(url_for("claims.review", stage=request.form.get("back") or None))
