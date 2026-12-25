from tests.base import AppTestCase, GuardTests


class TestStatusAccess(GuardTests, AppTestCase):
    PAGES = [('GET', '/status')]
