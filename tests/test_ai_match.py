from tests.base import AppTestCase, GuardTests


class TestAiMatchAccess(GuardTests, AppTestCase):
    PAGES = [('GET', '/matches'),
             ('POST', '/matches/dismiss')]
