from unittest.mock import patch
from tests.base import AppTestCase


class TestLogout(AppTestCase):
    def test_signed_out_user_cannot_open_dashboard(self):
        response = self.app.test_client().get("/dashboard")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])

    def test_logout_clears_session(self):
        client = self.app.test_client()
        with client.session_transaction() as session:
            session["user_id"] = 5
        user = {"id": 5, "name": "Test", "role": "user", "status": "active", "email_verified": 1}
        with patch("app.UserModel.find", return_value=user):
            client.get("/logout")
        with client.session_transaction() as session:
            self.assertNotIn("user_id", session)
