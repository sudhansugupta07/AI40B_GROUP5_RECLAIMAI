from tests.base import AppTestCase, GuardTests


class TestRolesAccess(GuardTests, AppTestCase):
    PAGES = [('GET', '/roles'),
             ('POST', '/roles/1/assign'),
             ('GET', '/switch-role/x')]
