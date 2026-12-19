import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Flask Settings
SECRET_KEY = "change-this-to-a-random-secret-key"

# MySQL Database Settings
MYSQL_HOST = "localhost"
MYSQL_PORT = 3306
MYSQL_USER = "root"
MYSQL_PASSWORD = "15507"
MYSQL_PASSWORD = "wh@ti$12"
MYSQL_DATABASE = "reclaim_ai"

# Real login is required now that users live in MySQL (set True only for UI demos)
RC_DEMO_MODE = False

# Uploads (report photos)
UPLOAD_FOLDER = os.path.join(BASE_DIR, "app", "static", "uploads")
MAX_CONTENT_LENGTH = 16 * 1024 * 1024
MAX_IMAGES_PER_REPORT = 5
IMAGE_MAX_SIDE = 1280
IMAGE_QUALITY = 80
