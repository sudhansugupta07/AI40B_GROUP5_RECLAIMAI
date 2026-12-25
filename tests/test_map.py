from tests.base import AppTestCase, GuardTests


class TestMapAccess(GuardTests, AppTestCase):
    PAGES = [('GET', '/map'),
             ('GET', '/api/map-data')]
