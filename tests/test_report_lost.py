from tests.base import AppTestCase, GuardTests


class TestReportLostAccess(GuardTests, AppTestCase):
    PAGES = [('GET', '/report/lost'),
             ('POST', '/report/lost')]
