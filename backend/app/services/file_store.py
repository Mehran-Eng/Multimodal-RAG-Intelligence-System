"""
File storage service.
Uses local filesystem (can be swapped to MinIO/S3 later).
"""
import os
import shutil
import logging
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class FileStoreService:
    """Manages file storage on local filesystem."""

    def __init__(self):
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    def get_user_dir(self, user_id: int) -> str:
        """Get user-specific upload directory."""
        user_dir = os.path.join(settings.UPLOAD_DIR, str(user_id))
        os.makedirs(user_dir, exist_ok=True)
        return user_dir

    def save_file(self, user_id: int, filename: str, content: bytes) -> str:
        """Save file and return path."""
        user_dir = self.get_user_dir(user_id)
        file_path = os.path.join(user_dir, filename)
        with open(file_path, "wb") as f:
            f.write(content)
        logger.info(f"Saved file: {file_path} ({len(content)} bytes)")
        return file_path

    def delete_file(self, file_path: str) -> bool:
        """Delete a file."""
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.info(f"Deleted file: {file_path}")
                return True
        except Exception as e:
            logger.error(f"Failed to delete {file_path}: {e}")
        return False

    def delete_user_dir(self, user_id: int) -> bool:
        """Delete entire user directory."""
        user_dir = os.path.join(settings.UPLOAD_DIR, str(user_id))
        try:
            if os.path.exists(user_dir):
                shutil.rmtree(user_dir)
                return True
        except Exception as e:
            logger.error(f"Failed to delete user dir: {e}")
        return False


# Singleton
file_store = FileStoreService()
