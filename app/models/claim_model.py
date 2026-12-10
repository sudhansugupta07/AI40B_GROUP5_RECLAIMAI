from app.database import Database
from app.models.base_model import BaseModel


class ClaimModel(BaseModel):
    table = "ownership_claims"
    columns = ("user_id", "found_report_id", "lost_report_id", "match_score", "verification_confidence", "status")

    @classmethod
    def find_for(cls, user_id, found_report_id):
        return cls.find_by(user_id=user_id, found_report_id=found_report_id)

    @classmethod
    def add_answers(cls, claim_id, pairs):
        """Private answers (question, answer). Never shown to the finder."""
        Database.execute_many("INSERT INTO claim_answers (claim_id, question, answer) VALUES (%s,%s,%s)",
                              [(claim_id, question, answer) for question, answer in pairs])

    @classmethod
    def answers(cls, claim_id):
        return Database.fetch_all("SELECT question, answer FROM claim_answers WHERE claim_id = %s ORDER BY id", (claim_id,))
