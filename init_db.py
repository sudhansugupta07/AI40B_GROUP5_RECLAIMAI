"""Run:  python init_db.py
Creates the database and every table, adds any new columns to an existing database,
and loads demo data. Safe to run again at any time."""
import importlib.util
import os

ROOT = os.path.dirname(os.path.abspath(__file__))

# Load database.py directly so the tables can be created even if the Flask app cannot start yet
_spec = importlib.util.spec_from_file_location("reclaim_database", os.path.join(ROOT, "app", "database.py"))
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
Database = _module.Database

if __name__ == "__main__":
    Database.init_schema()
    Database.seed()
    Database.seed_sprint3()
    Database.seed_sprint4()

    try:                                    # build the match alerts for the demo reports
        from app import create_app
        from app.controllers.alert_service import AlertService
        from app.controllers.trust_service import TrustService
        app = create_app()
        with app.app_context():
            AlertService().regenerate_all()
            TrustService.backfill()             # trust scores for activity from before they existed
            from app.controllers.report_helpers import ReportHelpers
            ReportHelpers.backfill_offline()    # map positions, colours, brands and AI category confidence for older reports
    except Exception as error:              # alerts are rebuilt automatically when new reports arrive
        print("Note: match alerts not generated:", error)

    print("Database ready. Demo logins: sita@mail.com (user), ram@mail.com (finder), "
          "maya@mail.com (staff), admin@mail.com (admin) - password: password123")
