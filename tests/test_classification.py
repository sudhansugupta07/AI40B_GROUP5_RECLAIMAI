import unittest
from app.controllers.classifier_service import CategoryClassifier
from tests.base import AppTestCase, GuardTests


class TestClassificationAccess(GuardTests, AppTestCase):
    PAGES = [('GET', '/classify'),
             ('GET', '/api/classify'),
             ('POST', '/classify/submit'),
             ('GET', '/classify/confirmation/x')]


class TestClassification(unittest.TestCase):
    def test_phone_is_electronics(self):
        self.assertEqual(CategoryClassifier.suggest("black samsung phone")["category"], "Electronics")

    def test_unknown_item_needs_review(self):
        result = CategoryClassifier.suggest("zzzz qqqq")
        self.assertEqual(result["category"], "Other")
        self.assertTrue(result["needs_review"])
