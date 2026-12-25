from unittest.mock import patch
from app.controllers.status_service import StatusService
from tests.base import AppTestCase, GuardTests


class TestNotificationsAccess(GuardTests, AppTestCase):
    PAGES = [('GET', '/notifications'),
             ('POST', '/notifications/1/read'),
             ('POST', '/notifications/updates/1/read'),
             ('POST', '/notifications/read-all'),
             ('POST', '/notifications/settings')]


class TestNotifications(AppTestCase):
    def test_notification_is_also_emailed(self):
        path = "app.controllers.status_service."
        with self.app.test_request_context(), patch(path + "StatusUpdateModel"), \
                patch(path + "Database.fetch_one", return_value={"email": "a@b.com"}), \
                patch(path + "EmailService.send") as send:
            StatusService.notify(1, "New chat message", "hi", "/recovery")
            self.assertEqual(send.call_args[0][0], "a@b.com")
