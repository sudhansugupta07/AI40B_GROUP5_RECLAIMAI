import unittest
from app.controllers.ownership_controller import OwnershipController
from tests.base import AppTestCase, GuardTests


class TestOwnershipAccess(GuardTests, AppTestCase):
    PAGES = [('GET', '/ownership'),
             ('POST', '/ownership/claim')]


class TestOwnershipSimilarity(unittest.TestCase):
    def test_same_answer_scores_full(self):
        self.assertEqual(OwnershipController._similarity("blue wallet", "blue wallet"), 1)

    def test_different_answer_scores_low(self):
        self.assertLess(OwnershipController._similarity("red umbrella", "blue wallet"), 0.5)
