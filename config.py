import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Flask Settings
SECRET_KEY = "change-this-to-a-random-secret-key"   # CHANGE: your own random key

# MySQL Database Settings
MYSQL_HOST = "localhost"
MYSQL_PORT = 3306
MYSQL_USER = "root"
MYSQL_PASSWORD = "root"                             # CHANGE if your MySQL password is different
MYSQL_DATABASE = "reclaim_ai"

# Real login is required now that users live in MySQL (set True only for UI demos)
RC_DEMO_MODE = False

# Uploads (report photos)
UPLOAD_FOLDER = os.path.join(BASE_DIR, "app", "static", "uploads")
MAX_CONTENT_LENGTH = 16 * 1024 * 1024
MAX_IMAGES_PER_REPORT = 5
IMAGE_MAX_SIDE = 1280
IMAGE_QUALITY = 80

# Email (verification codes, password reset)
MAIL_SERVER = "smtp.gmail.com"
MAIL_PORT = 587
MAIL_USERNAME = "reclaimai6@gmail.com"
MAIL_PASSWORD = "rwjg uphb hlfx szyz"
MAIL_FROM = "ReclaimAI <reclaimai6@gmail.com>"
MAIL_DEV_SHOW_CODES = True
REQUIRE_EMAIL_VERIFICATION = True

# Free external APIs (optional)
EXTERNAL_APIS_ENABLED = True
EXTERNAL_API_TIMEOUT = 3
EXTERNAL_API_USER_AGENT = "ReclaimAI/1.0 (student project)"
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
DATAMUSE_URL = "https://api.datamuse.com/words"
MAP_TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
DEFAULT_MAP_CENTER = (27.7172, 85.3240)   # Kathmandu