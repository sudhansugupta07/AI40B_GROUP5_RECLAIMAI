from tests.base import AppTestCase, GuardTests


class TestModerationAccess(GuardTests, AppTestCase):
    PAGES = [('GET', '/moderation'),
             ('POST', '/moderation/report/x/x'),
             ('POST', '/moderation/account/1/x'),
             ('POST', '/moderation/chats/1/review')]
