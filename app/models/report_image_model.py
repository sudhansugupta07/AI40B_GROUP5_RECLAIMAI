from app.database import Database
from app.models.base_model import BaseModel


class ReportImageModel(BaseModel):
    table = "report_images"
    columns = ("report_type", "report_id", "file_name")

    @classmethod
    def add_many(cls, report_type, report_id, file_names):
        if file_names:
            Database.execute_many("INSERT INTO report_images (report_type, report_id, file_name) VALUES (%s,%s,%s)",
                                  [(report_type, report_id, name) for name in file_names])

    @classmethod
    def for_report(cls, report_type, report_id):
        return Database.fetch_all("SELECT * FROM report_images WHERE report_type = %s AND report_id = %s ORDER BY id",
                                  (report_type, report_id))
