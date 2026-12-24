from app.controllers.match_scorer import MatchScorer
from app.controllers.sample_data import SampleData
from app.models.alert_model import MatchAlertModel
from app.models.duplicate_model import DuplicateModel
from app.models.found_report_model import FoundReportModel
from app.models.lost_report_model import LostReportModel
from app.models.match_models import MatchResultModel
<<<<<<< HEAD
from app.models.report_image_model import ReportImageModel
=======
>>>>>>> dee08fbdfb9da6819612d299818177f0231f8aea


class AlertService:
    """Creates a potential-match alert for the lost report's owner whenever a new report arrives."""

    MIN_STORED_SCORE = 40           # lowest alert sensitivity a user can pick

<<<<<<< HEAD
    def __init__(self):
        self.images = {"lost": ReportImageModel.first_image_map("lost"), "found": ReportImageModel.first_image_map("found")}

    def _as_input(self, row, time_key, kind):
=======
    @staticmethod
    def _as_input(row, time_key):
>>>>>>> dee08fbdfb9da6819612d299818177f0231f8aea
        return {"category": row["category"], "description": row["description"], "location": row["location"],
                "when": row[time_key].strftime(SampleData.TIME_FORMAT), "image": self.images[kind].get(row["id"])}

    def _alert(self, scorer, lost, found, skip, rows):
        if lost["user_id"] == found["user_id"] or f"LR-{lost['id']}" in skip or f"FR-{found['id']}" in skip:
            return
<<<<<<< HEAD
        result = scorer.compute(self._as_input(lost, "lost_at", "lost"), self._as_input(found, "found_at", "found"))
=======
        result = scorer.compute(self._as_input(lost, "lost_at"), self._as_input(found, "found_at"))
>>>>>>> dee08fbdfb9da6819612d299818177f0231f8aea
        if result["total"] >= 30:
            rows.append(MatchResultModel.row(lost["id"], found["id"], result))       # keep the factor scores
        if result["total"] >= self.MIN_STORED_SCORE:
            MatchAlertModel.upsert(lost["user_id"], lost["id"], found["id"], result["total"])

    def for_found(self, found_id):
        found = FoundReportModel.find(found_id)
        if found and not found["removed"]:
            scorer, skip, rows = MatchScorer(), DuplicateModel.merged_secondaries(), []   # merged duplicates never alert twice
            for lost in LostReportModel.open_reports():
                self._alert(scorer, lost, found, skip, rows)
            MatchResultModel.save_many(rows)

    def for_lost(self, lost_id):
        lost = LostReportModel.find(lost_id)
        if lost and lost["status"] == "open" and not lost["removed"]:
            scorer, skip, rows = MatchScorer(), DuplicateModel.merged_secondaries(), []
            for found in FoundReportModel.open_reports(exclude_user_id=lost["user_id"]):
                self._alert(scorer, lost, found, skip, rows)
            MatchResultModel.save_many(rows)

    def regenerate_all(self):
        for lost in LostReportModel.open_reports():
            self.for_lost(lost["id"])
            