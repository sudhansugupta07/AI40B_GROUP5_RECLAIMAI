"""Run once:  python init_db.py   (creates the database, tables and demo data)"""
import importlib.util
import os

# Load database.py directly so this script works even before the whole Flask app can start
_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app", "database.py")
_spec = importlib.util.spec_from_file_location("reclaim_database", _path)
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
Database = _module.Database

if __name__ == "__main__":
    Database.init_schema()
    Database.seed()
    print("Database ready. Demo logins: sita@mail.com (user), ram@mail.com (finder), "
          "maya@mail.com (staff), admin@mail.com (admin) - password: password123")
