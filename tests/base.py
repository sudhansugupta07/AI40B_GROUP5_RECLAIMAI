import unittest
from app import create_app


class AppTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config.update(TESTING=True)


class GuardTests:
    """Signed-out visitors must be sent to the login page. Subclasses list their URLs."""
    PAGES = []

    def test_requires_login(self):
        client = self.app.test_client()
        for method, url in self.PAGES:
            with self.subTest(url=url):
                response = client.open(url, method=method)
                self.assertEqual(response.status_code, 302)
                self.assertIn("/login", response.headers["Location"])
