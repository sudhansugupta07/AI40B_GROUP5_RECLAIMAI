from tests.base import AppTestCase, GuardTests


class TestUploadAccess(GuardTests, AppTestCase):
    PAGES = [('GET', '/upload'),
             ('POST', '/upload/add'),
             ('POST', '/upload/x/delete'),
             ('POST', '/upload/x/replace'),
             ('POST', '/upload/complete')]
