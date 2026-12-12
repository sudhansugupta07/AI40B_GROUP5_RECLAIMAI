from app.database import Database
from app.models.base_model import BaseModel
from app.models.report_model import TIME_FORMAT


class AuditLogModel(BaseModel):
    table = "audit_log"
    columns = ("admin_id", "action", "target")

    @classmethod
    def log(cls, actor_id, action, target):
        cls.create(admin_id=actor_id, action=action, target=str(target)[:255])

    @classmethod
    def recent(cls, limit=25):
        rows = Database.fetch_all(
            "SELECT a.admin_id, COALESCE(u.name, 'System') AS admin, a.action, a.target, a.created_at "
            "FROM audit_log a LEFT JOIN users u ON u.id = a.admin_id ORDER BY a.id DESC LIMIT %s", (limit,))
        for row in rows:
            row["at"] = row["created_at"].strftime(TIME_FORMAT)
        return rows