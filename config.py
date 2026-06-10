import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "datacleaner-secret-2024")
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50 MB
    ALLOWED_EXTENSIONS = {"csv", "xlsx", "xls"}
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    EXPORT_FOLDER = os.path.join(BASE_DIR, "exports")
    SESSION_TIMEOUT = 3600  # 1 hour in seconds

    # Cleaning defaults
    DEFAULT_MISSING_STRATEGY = "mean"  # mean | median | mode | drop
    OUTLIER_IQR_FACTOR = 1.5
    MAX_PREVIEW_ROWS = 100
    CORRELATION_THRESHOLD = 0.8  # for strong correlation insight

    @staticmethod
    def init_app(app):
        os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
        os.makedirs(Config.EXPORT_FOLDER, exist_ok=True)
