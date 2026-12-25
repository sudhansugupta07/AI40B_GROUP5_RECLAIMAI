from tests.base import AppTestCase, GuardTests


class TestMatchingAccess(GuardTests, AppTestCase):
    PAGES = [('GET', '/matching'),
             ('POST', '/matching/rematch'),
             ('POST', '/matching/dismiss'),
             ('GET', '/matching/settings'),
             ('POST', '/matching/settings')]
