from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import secrets
from pathlib import Path

from app.db.session import get_db
from app.models.models import UploadSession
from app.schemas.schemas import UploadSessionOut, SelectSheetRequest, PreviewResponse
from app.core.config import get_settings
from app.utils.files import save_upload, delete_session_files, validate_upload
from app.services.data_service import get_sheet_names, read_dataframe, build_column_metadata, dataframe_preview

router = APIRouter(prefix="/api/uploads", tags=["uploads"])
settings = get_settings()


def _get_session_or_404(db: Session, session_id: str) -> UploadSession:
    sess = db.get(UploadSession, session_id)
    if not sess:
        raise HTTPException(status_code=404, detail="Session tidak ditemukan")
    if sess.expires_at and sess.expires_at < datetime.utcnow():
        sess.status = "expired"
        db.commit()
        raise HTTPException(status_code=410, detail="Session sudah kedaluwarsa. Silakan upload ulang.")
    return sess


@router.post("", response_model=UploadSessionOut)
async def upload_file(file: UploadFile = File(...), db: Session = Depends(get_db)):
    import uuid, shutil
    if not file.filename:
        raise HTTPException(status_code=400, detail="Nama file tidak valid")
    ext = Path(file.filename).suffix.lower()
    validate_upload(file.filename, file.size or 0)

    session_id = str(uuid.uuid4())
    session_token = secrets.token_urlsafe(24)
    stored_path, stored_name, size = save_upload(file, session_id)

    try:
        sheet_names = get_sheet_names(stored_path)
    except Exception:
        delete_session_files(session_id)
        raise

    now = datetime.utcnow()
    sess = UploadSession(
        id=session_id,
        session_token=session_token,
        original_filename=file.filename,
        stored_filename=stored_name,
        file_path=stored_path,
        file_size=size,
        file_type=ext.lstrip('.'),
        sheet_names=sheet_names,
        selected_sheet=sheet_names[0] if sheet_names else None,
        status="uploaded",
        expires_at=now + timedelta(hours=settings.session_ttl_hours),
    )
    db.add(sess)
    db.commit()
    db.refresh(sess)
    return _serialize_session(sess)


@router.get("/{session_id}", response_model=UploadSessionOut)
def get_session(session_id: str, db: Session = Depends(get_db)):
    sess = _get_session_or_404(db, session_id)
    return _serialize_session(sess)


@router.post("/{session_id}/select-sheet", response_model=UploadSessionOut)
def select_sheet(session_id: str, payload: SelectSheetRequest, db: Session = Depends(get_db)):
    sess = _get_session_or_404(db, session_id)
    sheet_names = sess.sheet_names or []
    if sheet_names and payload.sheet_name not in sheet_names and sess.file_type != 'csv':
        raise HTTPException(status_code=400, detail="Sheet tidak ditemukan")
    df = read_dataframe(sess.file_path, sheet_name=payload.sheet_name, header_row=payload.header_row)
    meta = build_column_metadata(df)
    sess.selected_sheet = payload.sheet_name
    sess.column_metadata = meta
    sess.row_count = int(len(df))
    sess.status = "ready"
    sess.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(sess)
    return _serialize_session(sess)


@router.get("/{session_id}/preview", response_model=PreviewResponse)
def preview_data(
    session_id: str,
    sheet_name: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    sess = _get_session_or_404(db, session_id)
    sheet = sheet_name or sess.selected_sheet or (sess.sheet_names[0] if sess.sheet_names else None)
    if not sheet:
        raise HTTPException(status_code=400, detail="Sheet belum dipilih")
    df = read_dataframe(sess.file_path, sheet_name=sheet)
    meta = build_column_metadata(df)
    preview = dataframe_preview(df, page=page, page_size=page_size)
    # keep session metadata in sync (lightweight)
    sess.selected_sheet = sheet
    sess.column_metadata = meta
    sess.row_count = int(len(df))
    sess.status = "ready"
    db.commit()
    return PreviewResponse(
        columns=meta,
        rows=preview["rows"],
        total_rows=preview["total_rows"],
        page=preview["page"],
        page_size=preview["page_size"],
        sheet_name=sheet,
    )


def _serialize_session(sess: UploadSession) -> dict:
    return {
        "id": sess.id,
        "session_token": sess.session_token,
        "original_filename": sess.original_filename,
        "file_type": sess.file_type,
        "file_size": sess.file_size,
        "sheet_names": sess.sheet_names or [],
        "selected_sheet": sess.selected_sheet,
        "column_metadata": sess.column_metadata or [],
        "row_count": sess.row_count,
        "status": sess.status,
        "created_at": sess.created_at,
        "expires_at": sess.expires_at,
    }

