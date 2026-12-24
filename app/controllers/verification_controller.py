import re
from difflib import SequenceMatcher
from flask import render_template, request, abort, flash, redirect, url_for
from app.controllers.trust_service import TrustService
from app.models.claim_model import ClaimModel
from app.controllers.roles_controller import AccessControl
from app.models.attribute_model import LostAttributeModel
from app.models.audit_log_model import AuditLogModel
from app.models.user_model import UserModel
from app.models.verification_model import VerificationModel


class VerificationController:
    """Sprint 3 - Story 5.3 Ownership verification (MySQL)."""

    PASS_MARK = 60              # confidence (%) needed to pass
    MIN_QUESTIONS = 2
    REPEATED_FAILURES = 3       # attempts after which the admin is alerted

    QUESTION_TEXT = {
        "unique_marks": "What unique marks does your item have?",
        "colour": "What colour is the item?",
        "brand": "What brand is the item?",
        "model": "What is the model of the item?",
    }

    def __init__(self):
        self.access = AccessControl()

    # ---------- helpers ----------

    @staticmethod
    def _ref(claim_id):
        return f"CL-{claim_id}"

    def _claim(self, claim_ref):
        match = re.fullmatch(r"CL-(\d+)", claim_ref or "")
        row = match and VerificationModel.claim_for_user(int(match.group(1)), self.access.current_user_id())
        if not row:
            abort(404)
        return self._shape(row)

    def _shape(self, row):
        saved = VerificationModel.result(row["id"])
        if saved:
            status, confidence, attempts = saved["status"], saved["confidence"], saved["attempts"]
        else:
            status = {"verified": "Verified", "rejected": "Verification Failed"}.get(row["claim_status"], "Under Review")
            confidence, attempts = None, 0
        return {"id": self._ref(row["id"]), "db_id": row["id"], "item": f"{row['category']} - {row['description'][:40]}",
                "reference": f"LR-{row['lost_report_id']}", "lost_report_id": row["lost_report_id"],
                "claim_status": row["claim_status"], "stage": row["stage"], "status": status, "confidence": confidence, "attempts": attempts}

    def _build_questions(self, claim):
        """Questions come only from private attributes (not in the public listing)."""
        private = LostAttributeModel.for_report(claim["lost_report_id"])
        questions = [{"key": key, "text": self.QUESTION_TEXT.get(key, key.replace("_", " ").capitalize() + "?")}
                     for key in private]
        if len(questions) < self.MIN_QUESTIONS:
            return None, private
        return questions, private

    @staticmethod
    def _matches(given, expected):
        given, expected = given.strip().lower(), str(expected).strip().lower()
        if not given:
            return False
        if given == expected or (len(given) >= 3 and (given in expected or expected in given)):
            return True
        return SequenceMatcher(None, given, expected).ratio() >= 0.8

    # ---------- actions ----------

    def index(self):
        mine = [self._shape(r) for r in VerificationModel.claims_for_user(self.access.current_user_id())]
        return render_template("verification.html", claims=mine, claim=None)

    def start(self, claim_id):
        claim = self._claim(claim_id)
        questions, _ = self._build_questions(claim)
        if questions is None:
            flash("This report does not have enough private details to build questions. Ask staff to review it.", "error")
            return redirect(url_for("verification.index"))
        return render_template("verification.html", claims=[], claim=claim, questions=questions, result=None)

    def submit(self, claim_id):
        claim = self._claim(claim_id)
        questions, private = self._build_questions(claim)
        if questions is None:
            abort(400)

        correct = sum(1 for q in questions if self._matches(request.form.get(q["key"], ""), private[q["key"]]))
        confidence = round(correct / len(questions) * 100)       # wrong answers lower the confidence
        passed = confidence >= self.PASS_MARK
        attempts = claim["attempts"] + 1

        # only the result is stored - the answers themselves are never saved
        VerificationModel.save_result(claim["db_id"], "Verified" if passed else "Verification Failed", confidence, attempts)
        user_id = self.access.current_user_id()
        if passed:
            TrustService.record(user_id, "verification_passed", claim["id"])
            ClaimModel.log_stage(claim["db_id"], claim["stage"], user_id, f"Passed the private questions ({confidence}%)")
        else:
            UserModel.add_failed_verification(user_id)
            TrustService.record(user_id, "verification_failed", f"{claim['id']}-{attempts}")
            if attempts >= self.REPEATED_FAILURES:
                AuditLogModel.log(user_id, "Repeated verification failures", claim["id"])

        claim.update(status="Verified" if passed else "Verification Failed", confidence=confidence, attempts=attempts)
        return render_template("verification.html", claims=[], claim=claim, questions=questions,
                               result={"confidence": confidence, "wrong": len(questions) - correct, "passed": passed})