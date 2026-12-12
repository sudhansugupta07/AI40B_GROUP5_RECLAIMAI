from app.controllers.matching_controller import MatchingController
from app.controllers.sample_data import SampleData
from app.models.alert_model import MatchAlertModel
from app.models.duplicate_model import DuplicateModel
from app.models.found_report_model import FoundReportModel
from app.models.lost_report_model import LostReportModel


class AlertService:
    """Creates a potential-match alert for the lost report's owner whenever a new report arrives."""

    MIN_STORED_SCORE = 40           # lowest alert sensitivity a user can pick

    def __init__(self):
        self.matcher = MatchingController()

    @staticmethod
    def _as_input(row, time_key):
        return {"category": row["category"], "description": row["description"], "location": row["location"],
                "when": row[time_key].strftime(SampleData.TIME_FORMAT)}

    def _alert(self, lost, found, skip):
        if lost["user_id"] == found["user_id"] or f"LR-{lost['id']}" in skip or f"FR-{found['id']}" in skip:
            return
        score = self.matcher.score(self._as_input(lost, "lost_at"), self._as_input(found, "found_at"))[0]
        if score >= self.MIN_STORED_SCORE:
            MatchAlertModel.upsert(lost["user_id"], lost["id"], found["id"], score)

    def for_found(self, found_id):
        found = FoundReportModel.find(found_id)
        if found and not found["removed"]:
            skip = DuplicateModel.merged_secondaries()          # merged duplicates never alert twice
            for lost in LostReportModel.open_reports():
                self._alert(lost, found, skip)

    def for_lost(self, lost_id):
        lost = LostReportModel.find(lost_id)
        if lost and lost["status"] == "open" and not lost["removed"]:
            skip = DuplicateModel.merged_secondaries()
            for found in FoundReportModel.open_reports(exclude_user_id=lost["user_id"]):
                self._alert(lost, found, skip)

    def regenerate_all(self):
        for lost in LostReportModel.open_reports():
            self.for_lost(lost["id"])