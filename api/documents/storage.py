"""Private local file storage. Paths are derived exclusively from UUIDs."""
from pathlib import Path
from uuid import UUID

from config import settings


def file_path(owner_id: UUID, document_id: UUID) -> Path:
    return Path(settings.UPLOAD_DIR) / str(owner_id) / str(document_id)


def remove_user_files(owner_id: UUID):
    directory = Path(settings.UPLOAD_DIR) / str(owner_id)
    if directory.exists():
        for path in directory.iterdir():
            if path.is_file():
                path.unlink()
        directory.rmdir()
