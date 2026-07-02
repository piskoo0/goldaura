import os
import uuid
from flask import current_app
from werkzeug.utils import secure_filename
from config import APP_DIR, UPLOADS_DIR, MEDIA_UPLOADS_DIR, ALLOWED_IMAGE_EXTENSIONS, ALLOWED_VIDEO_EXTENSIONS, MAX_MEDIA_SIZE


def allowed_image_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS


def allowed_file(filename, allowed_extensions):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed_extensions


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)


def ensure_uploads_dir():
    ensure_dir(UPLOADS_DIR)


def _resolve_static_relative_path(upload_path):
    static_root = os.path.join(APP_DIR, "static")
    return os.path.relpath(upload_path, static_root).replace("\\", "/")


def _resolve_static_path(path):
    if not path:
        return None
    normalized = path.replace("\\", "/").lstrip("/")
    if normalized.startswith("static/"):
        normalized = normalized[len("static/"):]
    return os.path.join(APP_DIR, "static", normalized)


def _build_upload_filename(filename, filename_hint=None, overwrite=False):
    original_name = secure_filename(filename or "upload")
    original_name = original_name.replace(" ", "-").replace("%20", "-")
    if not original_name:
        original_name = "upload"
    stem, ext = os.path.splitext(original_name)
    if not stem:
        stem = "upload"
    if not ext:
        ext = ""
    if filename_hint:
        stem = secure_filename(filename_hint).replace(" ", "-").replace("%20", "-") or "upload"
    if overwrite:
        return f"{stem}{ext}"
    return f"{stem}-{uuid.uuid4().hex}{ext}"


def save_media_upload(upload, allowed_extensions, target_dir=MEDIA_UPLOADS_DIR, max_size=MAX_MEDIA_SIZE, existing_path=None, filename_hint=None, overwrite=False):
    if not upload or not getattr(upload, 'filename', None):
        return None
    filename = secure_filename(upload.filename)
    filename = filename.replace(' ', '-').replace('%20', '-')
    if not allowed_file(filename, allowed_extensions):
        return None
    upload.seek(0, os.SEEK_END)
    size = upload.tell()
    upload.seek(0)
    if size > max_size:
        return None
    ensure_dir(target_dir)
    output_filename = _build_upload_filename(filename, filename_hint=filename_hint, overwrite=overwrite)
    upload_path = os.path.join(target_dir, output_filename)
    if overwrite and os.path.exists(upload_path):
        os.remove(upload_path)
    upload.save(upload_path)
    relative_path = _resolve_static_relative_path(upload_path)
    if existing_path and not overwrite:
        old_path = _resolve_static_path(existing_path)
        if old_path and os.path.exists(old_path) and os.path.abspath(old_path) != os.path.abspath(upload_path):
            os.remove(old_path)
    elif overwrite and existing_path:
        old_path = _resolve_static_path(existing_path)
        if old_path and os.path.exists(old_path) and os.path.abspath(old_path) != os.path.abspath(upload_path):
            os.remove(old_path)
    try:
        current_app.logger.info(
            "uploaded_media original=%s stored=%s saved_path=%s target_dir=%s",
            getattr(upload, 'filename', ''),
            output_filename,
            relative_path,
            target_dir,
        )
    except RuntimeError:
        pass
    return relative_path
