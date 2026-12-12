from app.database import Database
from app.models.base_model import BaseModel


class LostAttributeModel(BaseModel):
    """Private details of a lost item (colour, brand, marks...). Used for verification questions only."""
    table = "lost_report_attributes"
    columns = ("lost_report_id", "attr_key", "attr_value")

    @classmethod
    def save_many(cls, lost_report_id, attributes):
        for key, value in attributes.items():
            if value:
                Database.execute(
                    "INSERT INTO lost_report_attributes (lost_report_id, attr_key, attr_value) VALUES (%s,%s,%s) "
                    "ON DUPLICATE KEY UPDATE attr_value = VALUES(attr_value)", (lost_report_id, key, str(value)[:255]))

    @classmethod
    def for_report(cls, lost_report_id):
        rows = Database.fetch_all("SELECT attr_key, attr_value FROM lost_report_attributes WHERE lost_report_id = %s ORDER BY id",
                                  (lost_report_id,))
        return {row["attr_key"]: row["attr_value"] for row in rows}


class SavedAttributeModel(BaseModel):
    table = "saved_attributes"
    columns = ("user_id", "category", "colour", "brand", "model", "marks")

    @classmethod
    def recent(cls, user_id, limit=10):
        return Database.fetch_all("SELECT category, colour, brand, model, marks FROM saved_attributes "
                                  "WHERE user_id = %s ORDER BY id DESC LIMIT %s", (user_id, limit))
    