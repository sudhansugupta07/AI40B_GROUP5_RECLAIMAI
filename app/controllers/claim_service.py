from app.models.claim_model import ClaimModel
from app.models.found_report_model import FoundReportModel
from app.models.lost_report_model import LostReportModel
from app.models.recovery_case_model import RecoveryCaseModel
from app.models.recovery_point_model import RecoveryPointModel


class ClaimService:
    """A verified claim opens a recovery case and locks both reports."""

    @staticmethod
    def activate(claim_id):
        claim = ClaimModel.find(claim_id)
        existing = RecoveryCaseModel.for_claim(claim_id)
        if existing:
            return existing["id"]
        found = FoundReportModel.find(claim["found_report_id"])
        point_id = found["recovery_point_id"]
        if not point_id:
            points = RecoveryPointModel.verified_points()
            point_id = points[0]["id"] if points else None
        case_id = RecoveryCaseModel.create(claim_id=claim_id, recovery_point_id=point_id, stage=2)
        RecoveryCaseModel.add_message(case_id, "Ownership verified. Use this chat to arrange the handover. "
                                               "Contact details stay hidden.")
        ClaimModel.update(claim_id, status="verified")
        FoundReportModel.update(found["id"], status="claimed")
        LostReportModel.update(claim["lost_report_id"], status="claimed")
        return case_id