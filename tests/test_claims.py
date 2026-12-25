from unittest.mock import patch
from flask import session
from app.controllers.finder_check import finder_check
from app.controllers.finder_matches import potential_owners
from tests.base import AppTestCase, GuardTests


class TestClaimsAccess(GuardTests, AppTestCase):
    PAGES = [('GET', '/claims'),
             ('GET', '/claims/1/finder'),
             ('GET', '/claims/review'),
             ('POST', '/claims/1/advance')]


class TestFinderFeatures(AppTestCase):
    def test_stranger_cannot_open_finder_questions(self):
        path = "app.controllers.finder_check."
        with self.app.test_request_context(), \
                patch(path + "ClaimModel.find", return_value={"found_report_id": 3}), \
                patch(path + "FoundReportModel.find", return_value={"user_id": 2}):
            session["user_id"] = 99
            with self.assertRaises(Exception) as caught:
                finder_check(1)
            self.assertEqual(caught.exception.code, 404)

    def test_match_list_hides_private_description(self):
        with patch("app.controllers.finder_matches.Database.fetch_all", return_value=[]) as query:
            potential_owners(2)
            self.assertNotIn("description", query.call_args[0][0])
