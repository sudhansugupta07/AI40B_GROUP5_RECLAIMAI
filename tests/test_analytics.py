from tests.base import AppTestCase, GuardTests


class TestAnalyticsAccess(GuardTests, AppTestCase):
    PAGES = [('GET', '/analytics'),
             ('GET', '/analytics/export.csv')]
