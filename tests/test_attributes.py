from tests.base import AppTestCase, GuardTests


class TestAttributesAccess(GuardTests, AppTestCase):
    PAGES = [('GET', '/attributes'),
             ('POST', '/attributes/analyse'),
             ('POST', '/attributes/confirm')]
