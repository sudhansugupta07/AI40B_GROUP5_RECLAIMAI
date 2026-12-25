from tests.base import AppTestCase, GuardTests


class TestRecoveryPointsAccess(GuardTests, AppTestCase):
    PAGES = [('GET', '/recovery-points'),
             ('POST', '/recovery-points/add'),
             ('POST', '/recovery-points/1/verify'),
             ('POST', '/recovery-points/handover'),
             ('POST', '/recovery-points/handover/1/confirm')]
