import re
from difflib import SequenceMatcher
from flask import render_template, request, redirect, url_for, flash
from app.controllers.matching_controller import MatchingController
from app.controllers.roles_controller import AccessControl
from app.controllers.sample_data import SampleData
from app.models.claim_model import ClaimModel
from app.models.found_report_model import FoundReportModel
from app.models.lost_report_model import LostReportModel
from app.models.recovery_case_model import RecoveryCaseModel
from app.models.recovery_point_model import RecoveryPointModel
from app.models.user_model import UserModel


class OwnershipController:
    """Private-question ownership verification. Answers are checked against the owner's own lost report."""

    VERIFIED_AT = 70
    REVIEW_AT = 40

    def __init__(self):
        self.access = AccessControl()
        self.matcher = MatchingController()

    # ---------- helpers ----------

    @staticmethod
    def _as_match_input(row, time_key):
        return {"category": row["category"], "description": row["description"], "location": row["location"],
                "when": row[time_key].strftime(SampleData.TIME_FORMAT)}

    def _questions(self, lost):
        """(field name, question, text from the lost report the answer is compared with)."""
        return [("q1", "What unique marks does your item have?", lost["unique_marks"] or lost["description"]),
                ("q2", "Describe the colour, brand or type of the item.", lost["description"]),
                ("q3", "Where exactly did you lose it?", lost["location"])]

    @staticmethod
    def _similarity(answer, reference):
        words = lambda text: set(re.findall(r"[a-z0-9]{3,}", text.lower()))
        ref, ans = words(reference), words(answer)
        overlap = len(ref & ans) / len(ref) if ref else 0
        return max(overlap, SequenceMatcher(None, answer.lower(), reference.lower()).ratio())

    def _pick_found(self, user_id, lost):
        """Use ?found_id=, otherwise the open found report that matches the user's lost report best."""
        found_id = request.args.get("found_id", type=int) or request.form.get("found_id", type=int)
        if found_id:
            return FoundReportModel.find(found_id)
        best, best_score = None, -1
        for found in FoundReportModel.open_reports(exclude_user_id=user_id):
            score = self.matcher.score(self._as_match_input(lost, "lost_at"), self._as_match_input(found, "found_at"))[0]
            if score > best_score:
                best, best_score = found, score
        return best

    @staticmethod
    def _tracker(status):
        done = {None: 1, "pending": 1, "review": 2, "rejected": 2, "verified": 3}[status]
        names = ["Match found", "Answer questions", "Verification", "Handover"]
        steps = []
        for i, name in enumerate(names, start=1):
            state = "done" if i <= done else ("current" if i == done + 1 else "pending")
            steps.append({"n": i, "name": name, "state": state})
        return steps

    def _render(self, found, lost, claim=None, answers=None, errors=None, status=200):
        match_score = claim["match_score"] if claim else (
            self.matcher.score(self._as_match_input(lost, "lost_at"), self._as_match_input(found, "found_at"))[0]
            if found and lost else 0)
        case = RecoveryCaseModel.for_claim(claim["id"]) if claim and claim["status"] == "verified" else None
        return render_template(
            "ownership.html", found=found, lost=lost, claim=claim, case=case, match_score=match_score,
            questions=self._questions(lost) if lost else [], answers=answers or {}, errors=errors or {},
            tracker=self._tracker(claim["status"] if claim else None)), status

    # ---------- actions ----------

    def index(self):
        user_id = self.access.current_user_id()
        lost = LostReportModel.latest_open_for_user(user_id)
        found = self._pick_found(user_id, lost) if lost else None
        claim = ClaimModel.find_for(user_id, found["id"]) if found else None
        if claim:
            lost = LostReportModel.find(claim["lost_report_id"]) or lost
        return self._render(found, lost, claim)

    def submit(self):
        user_id = self.access.current_user_id()
        lost = LostReportModel.latest_open_for_user(user_id)
        found = FoundReportModel.find(request.form.get("found_id", type=int) or 0)
        if not lost or not found or found["status"] != "open" or found["user_id"] == user_id:
            flash("That item is not available to claim.", "error")
            return redirect(url_for("ownership.index"))
        if ClaimModel.find_for(user_id, found["id"]):
            flash("You have already claimed this item.", "error")
            return redirect(url_for("ownership.index", found_id=found["id"]))

        questions = self._questions(lost)
        answers = {name: request.form.get(name, "").strip() for name, _, _ in questions}
        errors = {name: "This answer is required." for name, value in answers.items() if not value}
        if not request.form.get("confirm"):
            errors["confirm"] = "Please confirm before submitting."
        if errors:
            return self._render(found, lost, None, answers, errors, 400)

        confidence = round(sum(self._similarity(answers[name], reference) for name, _, reference in questions)
                           / len(questions) * 100)
        status = "verified" if confidence >= self.VERIFIED_AT else "review" if confidence >= self.REVIEW_AT else "rejected"
        match_score = self.matcher.score(self._as_match_input(lost, "lost_at"), self._as_match_input(found, "found_at"))[0]

        claim_id = ClaimModel.create(user_id=user_id, found_report_id=found["id"], lost_report_id=lost["id"],
                                     match_score=match_score, verification_confidence=confidence, status=status)
        ClaimModel.add_answers(claim_id, [(question, answers[name]) for name, question, _ in questions])

        if status == "verified":
            point_id = found["recovery_point_id"]
            if not point_id:
                verified_points = RecoveryPointModel.verified_points()
                point_id = verified_points[0]["id"] if verified_points else None
            case_id = RecoveryCaseModel.create(claim_id=claim_id, recovery_point_id=point_id, stage=2)
            RecoveryCaseModel.add_message(case_id, "Ownership verified. Use this chat to arrange the handover. "
                                                   "Contact details stay hidden.")
            ClaimModel.update(claim_id, status="verified")
            FoundReportModel.update(found["id"], status="claimed")
            LostReportModel.update(lost["id"], status="claimed")
            flash("Ownership verified.")
        elif status == "rejected":
            UserModel.add_failed_verification(user_id)
            flash("Verification failed. False claims are logged.", "error")
        else:
            flash("Your answers need a staff review.")
        return redirect(url_for("ownership.index", found_id=found["id"]))
