import contextlib
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.core.config import get_settings
from app.core.exceptions import BusinessRuleError

CHUNK = 64 * 1024
ALLOWED = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".pdf": "application/pdf",
    ".txt": "text/plain",
    ".csv": "text/csv",
    ".md": "text/markdown",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".zip": "application/zip",
}


def upload_root() -> Path:
    root = Path(get_settings().upload_dir)
    root.mkdir(parents=True, exist_ok=True)
    return root


def path_for(key: str) -> Path:
    return upload_root() / key


def clean_name(name: str | None) -> str:
    base = (name or "").replace("\\", "/").split("/")[-1]
    base = "".join(c for c in base if c.isprintable() and c not in '"<>|:*?;').strip()
    return base[:255] or "file"


def content_type_for(filename: str) -> str:
    content_type = ALLOWED.get(Path(filename).suffix.lower())
    if content_type is None:
        allowed = ", ".join(sorted(ALLOWED))
        raise BusinessRuleError("This file type is not allowed", [f"Allowed types: {allowed}"])
    return content_type


async def save(file: UploadFile) -> tuple[str, int]:
    limit = get_settings().max_upload_mb * 1024 * 1024
    key = uuid.uuid4().hex
    target = path_for(key)
    size = 0
    try:
        with target.open("wb") as out:
            while chunk := await file.read(CHUNK):
                size += len(chunk)
                if size > limit:
                    raise BusinessRuleError(
                        f"Files can be at most {get_settings().max_upload_mb} MB"
                    )
                out.write(chunk)
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    if size == 0:
        target.unlink(missing_ok=True)
        raise BusinessRuleError("The file is empty")
    return key, size


def remove(*keys: str) -> None:
    for key in keys:
        with contextlib.suppress(OSError):
            path_for(key).unlink(missing_ok=True)
