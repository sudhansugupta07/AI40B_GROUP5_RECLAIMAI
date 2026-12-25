from unittest.mock import patch
from flask import session
from app.controllers.recovery_controller import RecoveryController

RC = "app.controllers.recovery_controller."
CASE = {"id": 7, "stage": 3, "claimant_id": 1, "finder_id": 2}
from tests.base import AppTestCase, GuardTests


class TestRecoveryAccess(GuardTests, AppTestCase):
    PAGES = [('GET', '/recovery'),
             ('POST', '/recovery/1/message'),
             ('POST', '/recovery/1/book'),
             ('POST', '/recovery/1/report'),
             ('POST', '/recovery/1/confirm')]


class TestHandover(AppTestCase):
    def confirm(self, otp, log=()):
        messages = [{"kind": "system", "body": body} for body in log]
        with self.app.test_request_context(method="POST", data={"otp": otp}), \
                patch.object(RecoveryController, "_load_case", return_value=dict(CASE)), \
                patch.object(RecoveryController, "_is_staff", return_value=False), \
                patch(RC + "RecoveryCaseModel") as model, patch(RC + "TrustService"), \
                patch(RC + "StatusService"):
            model.messages.return_value = messages
            session["user_id"] = 1
            RecoveryController().confirm_handover(7)
            return model

    def code(self):
        with self.app.app_context():
            return RecoveryController._handover_code(7)

    def test_otp_is_six_digits_and_stable(self):
        self.assertRegex(self.code(), r"^\d{6}$")
        self.assertEqual(self.code(), self.code())

    def test_wrong_otp_does_not_close(self):
        wrong = "000000" if self.code() != "000000" else "111111"
        self.confirm(wrong).mark_handed_over.assert_not_called()

    def test_one_person_is_not_enough(self):
        self.confirm(self.code()).mark_handed_over.assert_not_called()

    def test_both_people_close_the_case(self):
        model = self.confirm(self.code(), ["OTP confirmed by the finder."])
        model.mark_handed_over.assert_called_once_with(7)
