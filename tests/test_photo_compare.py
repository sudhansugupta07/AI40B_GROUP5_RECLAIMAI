from tests.base import AppTestCase, GuardTests


class TestPhotoCompareAccess(GuardTests, AppTestCase):
    PAGES = [('GET', '/photo-compare')]
