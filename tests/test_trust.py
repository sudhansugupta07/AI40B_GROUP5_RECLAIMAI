from tests.base import AppTestCase, GuardTests


class TestTrustAccess(GuardTests, AppTestCase):
    PAGES = [('GET', '/profile'),
             ('GET', '/users/1/trust')]
