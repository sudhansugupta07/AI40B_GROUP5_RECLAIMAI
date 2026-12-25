from tests.base import AppTestCase, GuardTests


class TestReportFoundAccess(GuardTests, AppTestCase):
    PAGES = [('GET', '/report/found'),
             ('POST', '/report/found')]
