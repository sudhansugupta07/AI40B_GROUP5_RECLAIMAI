"""Plain MySQL access with PyMySQL. No ORM: every model writes its own SQL."""
import os
import pymysql
from pymysql.cursors import DictCursor
from flask import g, has_app_context, current_app
from werkzeug.security import generate_password_hash


class Database:

    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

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
            cur.execute(f"CREATE DATABASE IF NOT EXISTS `{name}` CHARACTER SET utf8mb4")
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
        ("users", "trust_score", "INT NOT NULL DEFAULT 50"),
        ("ownership_claims", "stage",
         "ENUM('Submitted','Under Review','Verification','Approved','Rejected') NOT NULL DEFAULT 'Submitted'"),
        ("ownership_claims", "rejection_reason", "VARCHAR(255) NULL"),
        ("users", "email_verified", "TINYINT(1) NOT NULL DEFAULT 1"),      # existing accounts stay verified
        ("lost_reports", "lat", "DECIMAL(9,6) NULL"), ("lost_reports", "lng", "DECIMAL(9,6) NULL"),
        ("lost_reports", "colour", "VARCHAR(40) NULL"), ("lost_reports", "brand", "VARCHAR(60) NULL"),
        ("lost_reports", "category_confidence", "INT NULL"), ("lost_reports", "needs_review", "TINYINT(1) NOT NULL DEFAULT 0"),
        ("found_reports", "lat", "DECIMAL(9,6) NULL"), ("found_reports", "lng", "DECIMAL(9,6) NULL"),
        ("found_reports", "colour", "VARCHAR(40) NULL"), ("found_reports", "brand", "VARCHAR(60) NULL"),
        ("found_reports", "category_confidence", "INT NULL"), ("found_reports", "needs_review", "TINYINT(1) NOT NULL DEFAULT 0"),
        ("found_reports", "vault_item_id", "INT NULL"),
        ("vault_items", "qr_token", "VARCHAR(40) NULL"),
        ("vault_items", "qr_active", "TINYINT(1) NOT NULL DEFAULT 0"),
        ("match_results", "image_score", "INT NULL"),
        ("match_results", "semantic_score", "INT NULL"),
    ]

    # Run once, right after the column in the key is added to an existing database
    BACKFILL = {
        ("vault_items", "qr_token"): ["ALTER TABLE vault_items ADD UNIQUE KEY uq_qr (qr_token)"],
        ("ownership_claims", "stage"): [
            "UPDATE ownership_claims SET stage = CASE status WHEN 'verified' THEN 'Approved' WHEN 'review' THEN 'Under Review' "
            "WHEN 'rejected' THEN 'Rejected' ELSE 'Submitted' END",
            "INSERT INTO claim_history (claim_id, stage, actor_id, note) "
            "SELECT id, stage, user_id, 'Imported from the earlier version' FROM ownership_claims",
        ],
    }

    @classmethod
    def migrate(cls):
        name = cls._cfg("MYSQL_DATABASE")
        conn = cls.connect()
        with conn.cursor() as cur:
            for table, column, definition in cls.MIGRATIONS:
                cur.execute("SELECT COUNT(*) AS n FROM information_schema.COLUMNS "
                            "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s AND COLUMN_NAME = %s", (name, table, column))
                if cur.fetchone()["n"] == 0:
                    cur.execute(f"ALTER TABLE `{table}` ADD COLUMN `{column}` {definition}")
                    for statement in cls.BACKFILL.get((table, column), []):
                        cur.execute(statement)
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
                     ("Admin", "admin@mail.com", "9800000004", hashed, "admin"),
                     ("Bikash Rai", "bikash@mail.com", "9800000005", hashed, "user")])
                cur.execute("UPDATE users SET failed_verifications = 4 WHERE email = 'bikash@mail.com'")

            cur.execute("SELECT COUNT(*) AS n FROM recovery_points")
            if cur.fetchone()["n"] == 0:
                cur.executemany(
                    "INSERT INTO recovery_points (name, address, type, phone, lat, lng, verified) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                    [("Block C Library Reception", "Block C, Ground Floor, Softwarica College", "Campus", "+977-900-4817263", 27.7046, 85.3271, 1),
                     ("Main Gate Security Desk", "Main Gate, Softwarica College", "Campus", "+977-900-7352914", 27.7043, 85.3268, 1),
                     ("Block A Admin Office", "Block A, Softwarica College", "Campus", "+977-900-2968435", 27.7045, 85.3272, 1),
                     ("Block H Canteen Counter", "Block H, Softwarica College", "Campus", "+977-900-6143879", 27.7047, 85.3269, 1),
                     ("Block H Security Desk", "Block H, Ground Floor, Softwarica College", "Campus", "+977-900-8526197", 27.7044, 85.3273, 0)])

            cur.execute("SELECT COUNT(*) AS n FROM lost_reports")
            if cur.fetchone()["n"] == 0:
                cur.execute(
                    "INSERT INTO lost_reports (user_id, category, lost_at, location, description, unique_marks, contact_pref) "
                    "VALUES (1,'Bag / Backpack', NOW() - INTERVAL 2 DAY, 'Block C Library, second floor', "
                    "'Black backpack with a laptop sleeve', 'elephant keychain, torn inside lining', 'In-app messaging only')")
                cur.execute(
                    "INSERT INTO found_reports (user_id, category, found_at, location, description, custody, recovery_point_id) "
                    "VALUES (2,'Bag / Backpack', NOW() - INTERVAL 1 DAY, 'Block C Library, near the reading tables', "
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
                    [(5, "Electronics", 51, "Block A, ground floor", "Black Samsung Galaxy phone, blue cover", "cat sticker on the back"),
                     (1, "Electronics", 48, "Block A corridor", "Black Samsung Galaxy phone with blue case", "cat sticker on the back"),
                     (5, "Other", 24, "Block C", "Free iPhone giveaway click link", None)])
                cur.execute(
                    "INSERT INTO found_reports (user_id, category, found_at, location, description, custody, recovery_point_id) "
                    "VALUES (2,'Electronics', NOW() - INTERVAL 24 HOUR, 'Block A, near the stairs', "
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

    @classmethod
    def seed_sprint4(cls):
        """Place coordinates for distance matching and a few vault items. Safe to run again."""
        conn = cls.connect()
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS n FROM areas")
            if cur.fetchone()["n"] == 0:
                cur.executemany(
                    "INSERT INTO areas (name, keywords, lat, lng) VALUES (%s,%s,%s,%s)",
                    [("College campus", "softwarica,block a,block c,block h,library,canteen,main gate,admin,campus,reception", 27.7045, 85.327),
                     ("Thamel", "thamel,tridevi", 27.7154, 85.3123),
                     ("Durbar Square", "durbar,basantapur,hanuman dhoka", 27.7042, 85.3075),
                     ("New Road", "new road,newroad,ratna park,ratnapark,bishal bazar", 27.7040, 85.3119),
                     ("Patan", "patan,lagankhel,jawalakhel,pulchowk,lalitpur", 27.6683, 85.3206),
                     ("Boudhanath", "boudha,boudhanath,jorpati", 27.7215, 85.3620),
                     ("Swayambhunath", "swayambhu,swoyambhu,monkey temple", 27.7149, 85.2906),
                     ("Bhaktapur", "bhaktapur", 27.6710, 85.4298),
                     ("Pashupatinath", "pashupati,gaushala,tilganga", 27.7109, 85.3488),
                     ("Airport", "airport,sinamangal,tribhuvan intl", 27.6966, 85.3591),
                     ("Baneshwor", "baneshwor,baneswor,minbhawan", 27.6914, 85.3420),
                     ("Lazimpat", "lazimpat,lainchaur,narayanhiti", 27.7220, 85.3240),
                     ("Balaju", "balaju", 27.7350, 85.3040),
                     ("Kalanki", "kalanki,kalimati,tahachal", 27.6934, 85.2814),
                     ("Koteshwor", "koteshwor,tinkune", 27.6784, 85.3494),
                     ("Kirtipur", "kirtipur", 27.6785, 85.2778)])
            cur.execute("SELECT COUNT(*) AS n FROM vault_items")
            if cur.fetchone()["n"] == 0:
                cur.executemany(
                    "INSERT INTO vault_items (user_id, name, category, description, identifying_details, usual_location) VALUES (%s,%s,%s,%s,%s,%s)",
                    [(1, "College backpack", "Bag / Backpack", "Black backpack with a laptop sleeve", "elephant keychain, torn inside lining", "Library"),
                     (1, "Samsung Galaxy phone", "Electronics", "Black Samsung phone with a blue case", "cat sticker on the back", "Block H")])
        conn.commit()
        conn.close()