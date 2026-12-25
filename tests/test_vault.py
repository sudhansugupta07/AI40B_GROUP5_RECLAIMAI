from tests.base import AppTestCase, GuardTests


class TestVaultAccess(GuardTests, AppTestCase):
    PAGES = [('GET', '/vault'),
             ('POST', '/vault/add'),
             ('POST', '/vault/1/update'),
             ('POST', '/vault/1/delete'),
             ('POST', '/vault/1/lost')]
