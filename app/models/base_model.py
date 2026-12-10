from app.database import Database


class BaseModel:
    """Tiny helper around raw SQL. Child classes set `table` and `columns` (the only writable columns)."""

    table = None
    primary_key = "id"
    columns = ()

    # ---------- helpers ----------

    @classmethod
    def _check(cls, names):
        for name in names:
            if name not in cls.columns and name != cls.primary_key:
                raise ValueError(f"Unknown column '{name}' for table '{cls.table}'")

    @classmethod
    def _where(cls, conditions):
        if not conditions:
            return "", ()
        cls._check(conditions.keys())
        clause = " AND ".join(f"`{key}` = %s" for key in conditions)
        return " WHERE " + clause, tuple(conditions.values())

    # ---------- generic queries ----------

    @classmethod
    def find(cls, record_id):
        return Database.fetch_one(f"SELECT * FROM `{cls.table}` WHERE `{cls.primary_key}` = %s", (record_id,))

    @classmethod
    def find_by(cls, **conditions):
        where, params = cls._where(conditions)
        return Database.fetch_one(f"SELECT * FROM `{cls.table}`{where} LIMIT 1", params)

    @classmethod
    def all(cls, order_by=None, **conditions):
        where, params = cls._where(conditions)
        order = f" ORDER BY {order_by}" if order_by else ""      # order_by is always a literal from our own code
        return Database.fetch_all(f"SELECT * FROM `{cls.table}`{where}{order}", params)

    @classmethod
    def count(cls, **conditions):
        where, params = cls._where(conditions)
        return Database.fetch_one(f"SELECT COUNT(*) AS n FROM `{cls.table}`{where}", params)["n"]

    @classmethod
    def create(cls, **data):
        cls._check(data.keys())
        names = ", ".join(f"`{key}`" for key in data)
        marks = ", ".join(["%s"] * len(data))
        return Database.execute(f"INSERT INTO `{cls.table}` ({names}) VALUES ({marks})", tuple(data.values()))

    @classmethod
    def update(cls, record_id, **data):
        cls._check(data.keys())
        assignments = ", ".join(f"`{key}` = %s" for key in data)
        Database.execute(f"UPDATE `{cls.table}` SET {assignments} WHERE `{cls.primary_key}` = %s",
                         tuple(data.values()) + (record_id,))

    @classmethod
    def delete(cls, record_id):
        Database.execute(f"DELETE FROM `{cls.table}` WHERE `{cls.primary_key}` = %s", (record_id,))
