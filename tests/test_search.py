from tests.base import AppTestCase, GuardTests


class TestSearchAccess(GuardTests, AppTestCase):
    PAGES = [('GET', '/search'),
             ('GET', '/api/search')]
