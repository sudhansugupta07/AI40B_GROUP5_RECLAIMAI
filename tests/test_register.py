from unittest.mock import patch
from tests.base import AppTestCase

AUTH = "app.controllers.auth_controller.UserModel."
USER = {"id": 5, "name": "Test", "role": "user", "status": "active", "email_verified": 1}
GOOD = {"name": "Test", "email": "a@b.com", "password": "secret123", "role": "finder"}


class TestRegister(AppTestCase):
    def register(self, existing=None, **changes):
        with patch(AUTH + "find_by_email", return_value=existing), patch(AUTH + "find_by", return_value=None):
            return self.app.test_client().post("/register", data={**GOOD, **changes})

    def test_page_opens(self):
        self.assertEqual(self.app.test_client().get("/register").status_code, 200)

    def test_missing_name(self):
        self.assertEqual(self.register(name="").status_code, 400)

    def test_bad_email(self):
        self.assertEqual(self.register(email="abc").status_code, 400)

    def test_short_password(self):
        self.assertEqual(self.register(password="123").status_code, 400)

    def test_duplicate_email(self):
        self.assertEqual(self.register(existing=USER).status_code, 400)

    def test_new_account_is_a_normal_user(self):
        self.app.config["REQUIRE_EMAIL_VERIFICATION"] = False
        with patch(AUTH + "register", return_value=5) as create:
            self.assertEqual(self.register().status_code, 302)
            self.assertEqual(create.call_args[0][4], "user")
