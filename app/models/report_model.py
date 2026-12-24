import re
from app.database import Database

TIME_FORMAT = "%Y-%m-%d %H:%M"


class ReportModel:
    """Lost + found reports as one list, in the shape the Sprint 3 pages use (id 'LR-3' / 'FR-2')."""

    UNION_SQL = (
        "SELECT CONCAT('LR-', id) AS id, id AS raw_id, 'lost' AS type, user_id, category, description, location, "
        "lost_at AS happened_at, status, flagged, removed, created_at, lat, lng, colour, brand, category_confidence, needs_review "
        "FROM lost_reports WHERE status <> 'draft' "
        "UNION ALL "
        "SELECT CONCAT('FR-', id), id, 'found', user_id, category, description, location, "
        "found_at, status, flagged, removed, created_at, lat, lng, colour, brand, category_confidence, needs_review "
        "FROM found_reports")

    @classmethod
    def all_reports(cls, exclude_removed=False, open_only=False):
        rows = Database.fetch_all(f"SELECT * FROM ({cls.UNION_SQL}) r ORDER BY created_at DESC, raw_id DESC")
        from app.models.report_image_model import ReportImageModel
        images = {"lost": ReportImageModel.first_image_map("lost"), "found": ReportImageModel.first_image_map("found")}
        reports = []
        for row in rows:
            row["image"] = images[row["type"]].get(row["raw_id"])
            row["lat"] = float(row["lat"]) if row["lat"] is not None else None
            row["lng"] = float(row["lng"]) if row["lng"] is not None else None
            row["needs_review"] = bool(row["needs_review"])
            row["when"] = row["happened_at"].strftime(TIME_FORMAT)
            row["flagged"], row["removed"] = bool(row["flagged"]), bool(row["removed"])
            if exclude_removed and row["removed"]:
                continue
            if open_only and row["status"] != "open":
                continue
            reports.append(row)
        return reports

    @staticmethod
    def parse_key(key):
        match = re.fullmatch(r"(LR|FR)-(\d+)", key or "")
        if not match:
            return None
        return ("lost_reports" if match.group(1) == "LR" else "found_reports"), int(match.group(2))

    @classmethod
    def exists(cls, key):
        parsed = cls.parse_key(key)
        return bool(parsed and Database.fetch_one(f"SELECT id FROM `{parsed[0]}` WHERE id = %s", (parsed[1],)))

    @classmethod
    def set_column(cls, key, column, value):
        """column is always 'flagged' or 'removed' (checked here)."""
        parsed = cls.parse_key(key)
        if not parsed or column not in ("flagged", "removed"):
            raise ValueError("bad report key or column")
        Database.execute(f"UPDATE `{parsed[0]}` SET `{column}` = %s WHERE id = %s", (1 if value else 0, parsed[1]))
