from tests.base import AppTestCase, GuardTests


class TestVerificationAccess(GuardTests, AppTestCase):
    PAGES = [('GET', '/verification'),
             ('GET', '/verification/x'),
             ('POST', '/verification/x/submit')]
