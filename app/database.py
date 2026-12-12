import os
import pymysql
from pymysql.cursors import DictCursor
from flask import g, has_app_context, current_app
from werkzeug.security import generate_password_hash


class Database:

    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(_file_)))

    # ---------- connection ----------

    @staticmethod
    def _cfg(name, default=None):
        if has_app_context():
            return current_app.config.get(name, default)
        import config
        return getattr(config, name, default)

    @classmethod
    def connect(cls, with_database=True):
        return pymysql.connect(
            host=cls._cfg("MYSQL_HOST", "localhost"),
            port=int(cls._cfg("MYSQL_PORT", 3306)),
            user=cls._cfg("MYSQL_USER", "root"),
            password=cls._cfg("MYSQL_PASSWORD", "root"),
            database=cls._cfg("MYSQL_DATABASE") if with_database else None,
            charset="utf8mb4",
            cursorclass=DictCursor,
            autocommit=False,
        )

    @classmethod
    def connection(cls):
        """One connection per request (kept on flask.g, closed by close())."""
        if not has_app_context():
            return cls.connect()
        if "db" not in g:
            g.db = cls.connect()
        else:
            g.db.ping(reconnect=True)
        return g.db

    @classmethod
    def close(cls, error=None):
        conn = g.pop("db", None)
        if conn is not None:
            conn.close()

    # ---------- queries ----------

    @classmethod
    def fetch_all(cls, sql, params=()):
        with cls.connection().cursor() as cur:
            cur.execute(sql, params)
            return list(cur.fetchall())

    @classmethod
    def fetch_one(cls, sql, params=()):
        with cls.connection().cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchone()

    @classmethod
    def execute(cls, sql, params=()):
        """INSERT / UPDATE / DELETE. Returns lastrowid (inserts) and commits."""
        conn = cls.connection()
        try:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                last_id = cur.lastrowid
            conn.commit()
            return last_id
        except Exception:
            conn.rollback()
            raise

    @classmethod
    def execute_many(cls, sql, rows):
        conn = cls.connection()
        try:
            with conn.cursor() as cur:
                cur.executemany(sql, rows)
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    # ---------- setup (python init_db.py) ----------

    @classmethod
    def init_schema(cls):
        """Create the database and every table from schema.sql."""
        name = cls._cfg("MYSQL_DATABASE")
        conn = cls.connect(with_database=False)
        with conn.cursor() as cur:
            cur.execute(f"CREATE DATABASE IF NOT EXISTS ⁠ {name} ⁠ CHARACTER SET utf8mb4")
        conn.commit()
        conn.close()

        with open(os.path.join(cls.ROOT, "schema.sql"), encoding="utf-8") as f:
            sql = "\n".join(line for line in f.read().splitlines() if not line.strip().startswith("--"))
        conn = cls.connect()
        with conn.cursor() as cur:
            for statement in filter(None, (s.strip() for s in sql.split(";"))):
                cur.execute(statement)
        conn.commit()
        conn.close()
        cls.migrate()

    # Columns added after the first release. CREATE TABLE IF NOT EXISTS never alters an existing
    # table, so databases created earlier get these through migrate().
    MIGRATIONS = [
        ("users", "status", "ENUM('active','suspended') NOT NULL DEFAULT 'active'"),
        ("lost_reports", "flagged", "TINYINT(1) NOT NULL DEFAULT 0"),
        ("lost_reports", "removed", "TINYINT(1) NOT NULL DEFAULT 0"),
        ("found_reports", "flagged", "TINYINT(1) NOT NULL DEFAULT 0"),
        ("found_reports", "removed", "TINYINT(1) NOT NULL DEFAULT 0"),
    ]

    @classmethod
    def migrate(cls):
        name = cls._cfg("MYSQL_DATABASE")
        conn = cls.connect()
        with conn.cursor() as cur:
            for table, column, definition in cls.MIGRATIONS:
                cur.execute("SELECT COUNT(*) AS n FROM information_schema.COLUMNS "
                            "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s AND COLUMN_NAME = %s", (name, table, column))
                if cur.fetchone()["n"] == 0:
                    cur.execute(f"ALTER TABLE ⁠ {table} ⁠ ADD COLUMN ⁠ {column} ⁠ {definition}")
        conn.commit()
        conn.close()

    @classmethod
    def seed(cls, password="password123"):
        """Demo users, recovery points and two sample reports (only when tables are empty)."""
        conn = cls.connect()
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS n FROM users")
            if cur.fetchone()["n"] == 0:
                hashed = generate_password_hash(password)
                cur.executemany(
                    "INSERT INTO users (name, email, phone, password_hash, role) VALUES (%s,%s,%s,%s,%s)",
                    [("Sita Gurung", "sita@mail.com", "9800000001", hashed, "user"),
                     ("Ram Thapa", "ram@mail.com", "9800000002", hashed, "finder"),
                     ("Maya Shrestha", "maya@mail.com", "9800000003", hashed, "staff"),
                     ("Admin Karki", "admin@mail.com", "9800000004", hashed, "admin"),
                     ("Bikash Rai", "bikash@mail.com", "9800000005", hashed, "user")])
                cur.execute("UPDATE users SET failed_verifications = 4 WHERE email = 'bikash@mail.com'")

            cur.execute("SELECT COUNT(*) AS n FROM recovery_points")
            if cur.fetchone()["n"] == 0:
                cur.executemany(
                    "INSERT INTO recovery_points (name, address, type, phone, lat, lng, verified) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                    [("Library Reception", "Main Library, Ground Floor", "Campus", "+977-1-5521001", 27.6683, 85.3206, 1),
                     ("Main Gate Security Desk", "Main Gate", "Campus", "+977-1-5521002", 27.6690, 85.3210, 1),
                     ("Admin Office", "Admin Block", "Campus", "+977-1-5521003", 27.6687, 85.3199, 1),
                     ("Canteen Counter", "Canteen", "Campus", "+977-1-5521004", 27.6680, 85.3202, 1),
                     ("Patan Campus Security Office", "Lagankhel, Lalitpur", "Campus", "+977-1-5521111", 27.6683, 85.3206, 0)])

            cur.execute("SELECT COUNT(*) AS n FROM lost_reports")
            if cur.fetchone()["n"] == 0:
                cur.execute(
                    "INSERT INTO lost_reports (user_id, category, lost_at, location, description, unique_marks, contact_pref) "
                    "VALUES (1,'Bag / Backpack', NOW() - INTERVAL 2 DAY, 'Library, second floor', "
                    "'Black backpack with a laptop sleeve', 'elephant keychain, torn inside lining', 'In-app messaging only')")
                cur.execute(
                    "INSERT INTO found_reports (user_id, category, found_at, location, description, custody, recovery_point_id) "
                    "VALUES (2,'Bag / Backpack', NOW() - INTERVAL 1 DAY, 'Library, near the reading tables', "
                    "'Black backpack with laptop compartment', 'dropped', 1)")
        conn.commit()
        conn.close()

    @classmethod
    def seed_sprint3(cls):
        """Extra demo reports for duplicates / moderation / alerts. Safe to run again."""
        conn = cls.connect()
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS n FROM lost_reports WHERE description LIKE 'Free iPhone giveaway%'")
            if cur.fetchone()["n"] == 0:
                cur.executemany(
                    "INSERT INTO lost_reports (user_id, category, lost_at, location, description, unique_marks) "
                    "VALUES (%s,%s, NOW() - INTERVAL %s HOUR, %s, %s, %s)",
                    [(5, "Electronics", 51, "Durbar Square, Kathmandu", "Black Samsung Galaxy phone, blue cover", "cat sticker on the back"),
                     (1, "Electronics", 48, "Kathmandu Durbar Square", "Black Samsung Galaxy phone with blue case", "cat sticker on the back"),
                     (5, "Other", 24, "Online", "Free iPhone giveaway click link", None)])
                cur.execute(
                    "INSERT INTO found_reports (user_id, category, found_at, location, description, custody, recovery_point_id) "
                    "VALUES (2,'Electronics', NOW() - INTERVAL 24 HOUR, 'Basantapur, Kathmandu', "
                    "'Black Samsung phone with blue case found on bench', 'held', NULL)")
            # private details used by the ownership-verification questions
            cur.execute("SELECT id, description, unique_marks FROM lost_reports")
            for row in cur.fetchall():
                cur.execute("SELECT COUNT(*) AS n FROM lost_report_attributes WHERE lost_report_id = %s", (row["id"],))
                if cur.fetchone()["n"] == 0 and row["unique_marks"]:
                    cur.execute("INSERT INTO lost_report_attributes (lost_report_id, attr_key, attr_value) VALUES (%s,'unique_marks',%s)",
                                (row["id"], row["unique_marks"]))
                    words = row["description"].lower()
                    for colour in ("black", "blue", "red", "white", "green", "brown"):
                        if colour in words:
                            cur.execute("INSERT INTO lost_report_attributes (lost_report_id, attr_key, attr_value) VALUES (%s,'colour',%s)",
                                        (row["id"], colour))
                            break
        conn.commit()
        conn.close()