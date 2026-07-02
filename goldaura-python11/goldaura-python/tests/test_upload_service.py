import os
import shutil
import tempfile

from config import APP_DIR
from services.upload_service import save_media_upload


class DummyUpload:
    def __init__(self, filename, data):
        self.filename = filename
        self._data = data
        self._position = 0

    def seek(self, offset, whence=0):
        if whence == 0:
            self._position = offset
        elif whence == 1:
            self._position += offset
        elif whence == 2:
            self._position = len(self._data) + offset
        return None

    def tell(self):
        return self._position

    def save(self, path):
        with open(path, "wb") as handle:
            handle.write(self._data)


def test_save_media_upload_keeps_uploaded_files_unique():
    target_dir = tempfile.mkdtemp(dir=os.path.join(APP_DIR, "static", "uploads"), prefix="test_upload_")
    try:
        first_upload = DummyUpload("photo.jpg", b"first")
        second_upload = DummyUpload("photo.jpg", b"second")

        first_saved = save_media_upload(first_upload, {"jpg"}, target_dir=target_dir)
        second_saved = save_media_upload(second_upload, {"jpg"}, target_dir=target_dir)

        assert first_saved is not None
        assert second_saved is not None
        assert first_saved != second_saved
        assert os.path.exists(os.path.join(APP_DIR, "static", first_saved.replace("/", os.sep)))
        assert os.path.exists(os.path.join(APP_DIR, "static", second_saved.replace("/", os.sep)))
    finally:
        shutil.rmtree(target_dir, ignore_errors=True)
