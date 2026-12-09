from flask import render_template, request, abort
from app.controllers.sample_data import SampleData
from app.controllers.roles_controller import AccessControl


class VerificationController:
    """Sprint 3 - Story 5.3 Ownership verification."""

    PASS_MARK = 60              # confidence (%) needed to pass
    MIN_QUESTIONS = 2

    def __init__(self):
        self.access = AccessControl()

    # ---------- helpers ----------

    def _claim(self, claim_id):
        claim = SampleData.CLAIMS.get(claim_id)
        if not claim or claim["user_id"] != self.access.current_user_id():
            abort(404)
        saved = SampleData.get_state("verif_results", {}).get(claim_id, {})
        return dict(claim, status=saved.get("status", "Under Review"),
                    confidence=saved.get("confidence"), attempts=saved.get("attempts", 0))

    def _build_questions(self, claim):
        """Questions come only from private attributes (not in the public listing)."""
        questions = [{"key": key, "text": SampleData.QUESTION_TEXT.get(key, key.replace("_", " ").capitalize() + "?")}
                     for key in claim["private"]]
        if len(questions) < self.MIN_QUESTIONS:
            abort(400)
        return questions

    # ---------- actions ----------

    def index(self):
        user_id = self.access.current_user_id()
        mine = [self._claim(cid) for cid, c in SampleData.CLAIMS.items() if c["user_id"] == user_id]
        return render_template("verification.html", claims=mine, claim=None)

    def start(self, claim_id):
        claim = self._claim(claim_id)
        return render_template("verification.html", claims=[], claim=claim,
                               questions=self._build_questions(claim), result=None)

    def submit(self, claim_id):
        claim = self._claim(claim_id)
        questions = self._build_questions(claim)

        correct = 0
        for question in questions:
            given = request.form.get(question["key"], "").strip().lower()
            if given and given == str(claim["private"][question["key"]]).lower():
                correct += 1

        confidence = round(correct / len(questions) * 100)       # wrong answers lower the confidence
        passed = confidence >= self.PASS_MARK

        # TODO (Sunday): save the result in MySQL and flag repeated failures to the admin
        results = dict(SampleData.get_state("verif_results", {}))
        results[claim_id] = {"status": "Verified" if passed else "Verification Failed",
                             "confidence": confidence, "attempts": claim["attempts"] + 1}
        SampleData.set_state("verif_results", results)          # the answers themselves are never stored

        claim.update(results[claim_id])
        return render_template("verification.html", claims=[], claim=claim, questions=questions,
                               result={"confidence": confidence, "wrong": len(questions) - correct, "passed": passed})
