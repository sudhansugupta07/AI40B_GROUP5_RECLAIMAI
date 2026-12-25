from unittest.mock import patch
from tests.base import AppTestCase

AUTH = "app.controllers.auth_controller.UserModel."
USER = {"id": 5, "name": "Test", "role": "user", "status": "active", "email_verified": 1}


class TestLogin(AppTestCase):
    def login(self, user, email="a@b.com", password="secret123", **extra):
        with patch(AUTH + "authenticate", return_value=user):
            return self.app.test_client().post("/login", data={"email": email, "password": password, **extra})

    def test_page_opens(self):
        self.assertEqual(self.app.test_client().get("/login").status_code, 200)

    def test_valid_login_goes_to_dashboard(self):
        response = self.login(USER)
        self.assertEqual(response.status_code, 302)
        self.assertIn("dashboard", response.headers["Location"])

    def test_wrong_password(self):
        self.assertEqual(self.login(None).status_code, 401)

    def test_email_without_at_sign(self):
        self.assertEqual(self.login(USER, email="abc.com").status_code, 400)

    def test_suspended_account(self):
        self.assertEqual(self.login({**USER, "status": "suspended"}).status_code, 403)

    def test_normal_user_cannot_use_staff_login(self):
        self.assertEqual(self.login(USER, role="admin").status_code, 403)
