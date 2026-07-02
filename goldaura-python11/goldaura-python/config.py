import os

APP_DIR = os.path.dirname(os.path.abspath(__file__))
SECRET_KEY = os.environ.get("SECRET_KEY", "change-me-in-prod")
UPLOADS_DIR = os.path.join(APP_DIR, "static", "uploads", "products")
MEDIA_UPLOADS_DIR = os.path.join(APP_DIR, "static", "uploads", "media")
ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp", "gif", "svg", "avif", "bmp", "ico"}
ALLOWED_VIDEO_EXTENSIONS = {"mp4", "webm", "ogv", "mov", "avi", "mkv"}
MAX_IMAGE_SIZE = 25 * 1024 * 1024
MAX_MEDIA_SIZE = 20 * 1024 * 1024
