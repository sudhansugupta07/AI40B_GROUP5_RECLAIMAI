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

    @classmethod
    def first_image_map(cls, report_type, ids=None):
        """{report id: first photo file} - used for photo similarity and thumbnails."""
        rows = Database.fetch_all("SELECT report_id, MIN(id) AS first_id FROM report_images WHERE report_type = %s GROUP BY report_id", (report_type,))
        wanted = set(ids) if ids is not None else None
        ids_by_report = {r["report_id"]: r["first_id"] for r in rows if wanted is None or r["report_id"] in wanted}
        if not ids_by_report:
            return {}
        files = {r["id"]: r["file_name"] for r in Database.fetch_all(
            "SELECT id, file_name FROM report_images WHERE id IN (%s)" % ",".join(["%s"] * len(ids_by_report)),
            tuple(ids_by_report.values()))}
        return {rid: files[fid] for rid, fid in ids_by_report.items() if fid in files}
