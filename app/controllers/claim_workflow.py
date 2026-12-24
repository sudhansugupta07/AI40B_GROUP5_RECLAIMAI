from app.controllers.claim_service import ClaimService
from app.controllers.status_service import StatusService
from app.controllers.trust_service import TrustService
from app.database import Database
from app.models.claim_model import ClaimModel


class ClaimWorkflow:
    """Sprint 4 - claim review workflow (story 5.4).

    Submitted -> Under Review -> Verification -> Approved / Rejected. Stages cannot be skipped. Every change is
    saved with the reviewer's id and the time. Only an approval opens the secure chat and the handover."""

    STAGES = ("Submitted", "Under Review", "Verification", "Approved", "Rejected")
    NEXT = {"Submitted": ("Under Review", "Rejected"),
            "Under Review": ("Verification", "Rejected"),
            "Verification": ("Approved", "Rejected")}

    @classmethod
    def advance(cls, claim_id, target, reviewer_id, reason=""):
        """Returns (ok, message)."""
        claim = ClaimModel.find(claim_id)
        if not claim:
            return False, "Claim not found."
        if target not in cls.NEXT.get(claim["stage"], ()):
            return False, f"A claim that is '{claim['stage']}' cannot move to '{target}'."
        ref = f"CL-{claim_id}"

        if target == "Rejected":
            reason = (reason or "").strip()
            if not reason:
                return False, "Write a reason. The owner will see it."
            ClaimModel.set_stage(claim_id, "Rejected", reviewer_id, reason=reason[:255])
            ClaimModel.update(claim_id, status="rejected")
            TrustService.record(claim["user_id"], "claim_rejected", ref)
            StatusService.notify(claim["user_id"], f"{ref} was rejected", f"Reason: {reason[:200]}", "/claims")
            return True, f"{ref} rejected."

        if target == "Approved":
            ClaimModel.set_stage(claim_id, "Approved", reviewer_id, "Approved. Chat and handover unlocked")
            ClaimService.activate(claim_id)                      # opens the recovery case (chat + handover)
            TrustService.record(claim["user_id"], "claim_approved", ref)
            StatusService.notify(claim["user_id"], f"{ref} was approved", "The secure chat and handover are now open.", "/recovery")
            found = Database.fetch_one("SELECT user_id FROM found_reports WHERE id = %s", (claim["found_report_id"],))
            if found:
                StatusService.notify(found["user_id"], "An owner was approved for the item you found",
                                     "Use the secure chat to arrange the handover.", "/recovery")
            return True, f"{ref} approved. Chat and handover are now open."

        ClaimModel.set_stage(claim_id, target, reviewer_id)
        StatusService.notify(claim["user_id"], f"{ref} is now {target}", "A reviewer moved your claim to the next stage.", "/claims")
        return True, f"{ref} moved to {target}."