import unittest
from unittest.mock import patch
from app.controllers.duplicate_controller import DuplicateController
from app.controllers.match_scorer import MatchScorer
from app.controllers.geocode_service import GeocodeService
from tests.base import AppTestCase, GuardTests


class TestDuplicatesAccess(GuardTests, AppTestCase):
    PAGES = [('GET', '/duplicates'),
             ('POST', '/duplicates/x/decide')]


class TestDuplicatesAndLocation(unittest.TestCase):
    def test_identical_reports_score_100(self):
        report = {"category": "Electronics", "description": "black phone", "location": "Block A",
                  "when": "2026-12-20 10:00"}
        self.assertEqual(DuplicateController().score_pair(report, report)[0], 100)

    def test_distance_between_same_point_is_zero(self):
        self.assertEqual(MatchScorer._haversine_km(27.7, 85.3, 27.7, 85.3), 0)

    def test_place_text_is_cleaned(self):
        self.assertEqual(GeocodeService._clean("  Block   A "), "block a")

    def test_known_block_gives_coordinates(self):
        areas = [{"words": ["block a"], "lat": 27.7045, "lng": 85.3270}]
        with patch("app.controllers.geocode_service.AreaModel.all_areas", return_value=areas):
            self.assertEqual(GeocodeService.from_areas("near Block A"), (27.7045, 85.3270))
