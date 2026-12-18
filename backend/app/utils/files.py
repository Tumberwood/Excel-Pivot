import os
import re
import secrets
from pathlib import Path
from fastapi import UploadFile, HTTPException
from app.core.config import get_settings

settings = get_settings()

ALLOWED_EXTS = {".xlsx", ".xls", ".csv"}


def safe_filename(name: str) -> str:
    name = os.path.basename(name)
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._")
    return name or "upload"


def validate_upload(filename: str, size: int) -> str:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTS:
        raise HTTPException(status_code=400, detail=f"Format file tidak didukung. Gunakan: {', '.join(sorted(ALLOWED_EXTS))}")
    max_bytes = settings.upload_max_mb * 1024 * 1024
    if size > max_bytes:
        raise HTTPException(status_code=400, detail=f"Ukuran file melebihi batas {settings.upload_max_mb} MB")
    return ext


def new_stored_name(original: str) -> str:
    ext = Path(original).suffix.lower()
    token = secrets.token_hex(8)
    return f"{token}{ext}"


def save_upload(file: UploadFile, session_id: str) -> tuple[str, str, int]:
    # file.size may be None depending on client; we stream-count
    original = file.filename or "upload"
    ext = validate_upload(original, file.size or 0)
    storage = settings.storage_path / "uploads" / session_id
    storage.mkdir(parents=True, exist_ok=True)
    stored = new_stored_name(original)
    dest = storage / stored
    size = 0
    max_bytes = settings.upload_max_mb * 1024 * 1024
    with dest.open("wb") as f:
        while True:
            chunk = file.file.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > max_bytes:
                f.close()
                dest.unlink(missing_ok=True)
                raise HTTPException(status_code=400, detail=f"Ukuran file melebihi batas {settings.upload_max_mb} MB")
            f.write(chunk)
    if size == 0:
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="File kosong")
    # revalidate ext/size now that we know real size
    validate_upload(original, size)
    return str(dest), stored, size


def delete_session_files(session_id: str) -> None:
    storage = settings.storage_path / "uploads" / session_id
    if storage.exists():
        for p in storage.glob("*"):
            try:
                p.unlink()
            except Exception:
                pass
        try:
            storage.rmdir()
        except Exception:
            pass
