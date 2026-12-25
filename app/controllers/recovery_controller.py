import hashlib
import hmac
import re
from datetime import datetime, timedelta
from flask import render_template, request, redirect, url_for, flash, abort, current_app
from app.controllers.roles_controller import AccessControl
from app.controllers.status_service import StatusService
from app.controllers.trust_service import TrustService
from app.models.support_models import ChatReportModel
from app.models.user_model import UserModel
from app.models.recovery_case_model import RecoveryCaseModel


class RecoveryController:

    STAGES = ["Matched", "Claim verified", "Handover booked", "Handed over"]
    NOTES = {
        1: "A potential match was found.",
        2: "Ownership is verified. Chat with the finder and book a handover slot.",
        3: "Handover slot booked. When you meet, both of you enter the OTP to complete it.",
        4: "Item handed over. Case closed.",
    }
    CONTACT_PATTERN = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+|\+?\d[\d\s().-]{6,}\d")
    SLOT_TIMES = [f"{h:02d}:00" for h in range(9, 17)]       # 9 AM - 4 PM, last slot ends at 5 PM
    SLOT_DAYS = 5
    SLOT_FMT = "%Y-%m-%d %H:%M"

    def __init__(self):
        self.access = AccessControl()

    # ---------- helpers ----------

    def _is_staff(self):
        return self.access.current_role() in ("staff", "admin")

    def _load_case(self, case_id):
        case = RecoveryCaseModel.detail(case_id)
        if not case:
            abort(404)
        user_id = self.access.current_user_id()
        if not self._is_staff() and user_id not in (case["claimant_id"], case["finder_id"]):
            abort(403)
        return case

    def _days(self):
        today = datetime.now().date()
        return [today + timedelta(days=i) for i in range(self.SLOT_DAYS)]

    # ---------- actions ----------

    def index(self):
        user_id = self.access.current_user_id()
        case_id = request.args.get("case_id", type=int)
        if case_id:
            case = self._load_case(case_id)
        else:
            case = RecoveryCaseModel.latest_any() if self._is_staff() else RecoveryCaseModel.latest_for_user(user_id)
        if not case:
            return render_template("recovery.html", case=None)

        taken = RecoveryCaseModel.taken_slots(case["recovery_point_id"], case["id"])
        now = datetime.now()
        slots = []
        for day in self._days():
            times = []
            for t in self.SLOT_TIMES:
                stamp = datetime.strptime(f"{day} {t}", self.SLOT_FMT)
                times.append({"time": t, "taken": stamp in [datetime.strptime(x, self.SLOT_FMT) for x in taken] or stamp <= now})
            slots.append({"day": day.isoformat(), "label": day.strftime("%a %d %b"), "times": times})

        other_id = case["finder_id"] if user_id == case["claimant_id"] else case["claimant_id"]
        other = UserModel.find(other_id)
        counterpart = {"id": other_id, "role": "Finder" if user_id == case["claimant_id"] else "Owner",
                       "score": other["trust_score"], "level": TrustService.level(other["trust_score"])} \
            if user_id in (case["claimant_id"], case["finder_id"]) else None
        return render_template(
            "recovery.html", case=case, counterpart=counterpart, stages=self.STAGES, note=self.NOTES.get(case["stage"], ""),
            messages=RecoveryCaseModel.messages(case["id"]), user_id=user_id, slots=slots,
            is_staff=self._is_staff())

    def send_message(self, case_id):
        case = self._load_case(case_id)
        body = request.form.get("message", "").strip()[:300]
        cleaned = self.CONTACT_PATTERN.sub("[hidden]", body)          # phone numbers and emails never appear in the chat
        if cleaned != body:
            flash("For your safety, phone numbers and email addresses are hidden. Arrange the handover through staff.", "error")
        if cleaned:
            sender = self.access.current_user_id()
            RecoveryCaseModel.add_message(case["id"], cleaned, sender)
            for person in {case["claimant_id"], case["finder_id"]} - {sender}:
                StatusService.notify(person, "New chat message", cleaned, f"/recovery?case_id={case['id']}")
        return redirect(url_for("recovery.index", case_id=case["id"]) + "#chat-title")

    def book(self, case_id):
        case = self._load_case(case_id)
        if self.access.current_user_id() != case["claimant_id"]:
            abort(403)
        if case["stage"] >= 4:
            flash("This case is already closed.", "error")
            return redirect(url_for("recovery.index", case_id=case_id))

        day, time = request.form.get("day", ""), request.form.get("time", "")
        valid_days = [d.isoformat() for d in self._days()]
        try:
            slot = datetime.strptime(f"{day} {time}", self.SLOT_FMT)
        except ValueError:
            slot = None
        taken = RecoveryCaseModel.taken_slots(case["recovery_point_id"], case["id"])
        if not slot or day not in valid_days or time not in self.SLOT_TIMES or slot <= datetime.now() \
                or slot.strftime(self.SLOT_FMT) in taken:
            flash("That slot is not available. Pick another time.", "error")
            return redirect(url_for("recovery.index", case_id=case_id))

        RecoveryCaseModel.book_slot(case["id"], slot)
        StatusService.notify(case["finder_id"], "A handover was booked", f"{slot.strftime('%a %d %b, %H:%M')} at {case['point_name']}.", "/recovery")
        RecoveryCaseModel.add_message(case["id"], f"Handover booked for {slot.strftime('%a %d %b, %H:%M')} at {case['point_name']}.")
        self._send_code(case)
        flash("Handover slot booked. An OTP was sent to you and the finder.")
        return redirect(url_for("recovery.index", case_id=case_id))

    def report_chat(self, case_id):
        """Either person can report the thread for abuse or suspicious behaviour; staff review it under Admin > Chats."""
        case = self._load_case(case_id)
        reason = request.form.get("reason", "").strip()[:255]
        if len(reason) < 5:
            flash("Please say briefly what is wrong (at least 5 characters).", "error")
        else:
            ChatReportModel.create(case_id=case["id"], reporter_id=self.access.current_user_id(), reason=reason)
            flash("Thank you. A staff member will review this chat.")
        return redirect(url_for("recovery.index", case_id=case["id"]))

    @staticmethod
    def _handover_code(case_id):
        """Same 6-digit code for owner and finder. Derived from SECRET_KEY, so no new table is needed."""
        digest = hmac.new(str(current_app.secret_key).encode(), f"handover:{case_id}".encode(), hashlib.sha256)
        return f"{int(digest.hexdigest(), 16) % 1000000:06d}"

    def _send_code(self, case):
        for person in {case["claimant_id"], case["finder_id"]}:
            StatusService.notify(person, "Your handover OTP",
                                 f"OTP: {self._handover_code(case['id'])}. Enter it only when you meet for the handover.",
                                 f"/recovery?case_id={case['id']}")

    def confirm_handover(self, case_id):
        case = self._load_case(case_id)
        back = redirect(url_for("recovery.index", case_id=case_id))
        if case["stage"] != 3:
            flash("This case is already closed." if case["stage"] >= 4 else "Book a handover slot first.", "error")
            return back
        if request.form.get("action") == "send":
            self._send_code(case)
            flash("OTP sent to the owner and the finder. Check Alerts or your email.")
            return back
        if not self._is_staff():                       # staff can still close a case without the OTP
            me = self.access.current_user_id()
            role, other = ("owner", "finder") if me == case["claimant_id"] else ("finder", "owner")
            log = [m["body"] for m in RecoveryCaseModel.messages(case["id"]) if m["kind"] == "system"]
            wrong = f"Wrong OTP entered by the {role}."
            if log.count(wrong) >= 5:
                flash("Too many wrong tries. Ask staff to confirm this handover.", "error")
                return back
            if request.form.get("otp", "").strip() != self._handover_code(case["id"]):
                RecoveryCaseModel.add_message(case["id"], wrong)
                flash("Wrong OTP.", "error")
                return back
            mine = f"OTP confirmed by the {role}."
            if mine not in log:
                RecoveryCaseModel.add_message(case["id"], mine)
            if f"OTP confirmed by the {other}." not in log:
                flash(f"OTP correct. Waiting for the {other} to enter it.")
                return back
        RecoveryCaseModel.mark_handed_over(case["id"])
        RecoveryCaseModel.add_message(case["id"], "Handover confirmed. Case closed.")
        TrustService.award_recovery(case["id"])
        for person in {case["claimant_id"], case["finder_id"]}:
            StatusService.notify(person, "Item handed over", "The handover was confirmed and the case is closed. Thank you.", "/status")
        flash("Handover completed.")
        return back