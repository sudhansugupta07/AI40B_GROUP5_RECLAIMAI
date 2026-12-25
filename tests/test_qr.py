from tests.base import AppTestCase, GuardTests


class TestQrAccess(GuardTests, AppTestCase):
    PAGES = [('POST', '/vault/1/qr/generate'),
             ('POST', '/vault/1/qr/deactivate'),
             ('GET', '/vault/1/qr.png')]
