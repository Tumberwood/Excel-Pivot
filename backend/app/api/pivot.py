from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from datetime import datetime
from pathlib import Path
import secrets

from app.db.session import get_db
from app.models.models import UploadSession
from app.schemas.schemas import PivotComputeRequest, PivotComputeResponse
from app.core.config import get_settings
from app.services.data_service import read_dataframe
from app.services.pivot_service import compute_pivot
from app.services.export_service import export_pivot_excel

router = APIRouter(prefix="/api/pivot", tags=["pivot"])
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


@router.post("/{session_id}/compute", response_model=PivotComputeResponse)
def compute(session_id: str, payload: PivotComputeRequest, db: Session = Depends(get_db)):
    sess = _get_session_or_404(db, session_id)
    sheet = payload.sheet_name or sess.selected_sheet or (sess.sheet_names[0] if sess.sheet_names else None)
    if not sheet:
        raise HTTPException(status_code=400, detail="Sheet belum dipilih")
    df = read_dataframe(sess.file_path, sheet_name=sheet)
    result = compute_pivot(df, payload.config.model_dump(), payload.options.model_dump())
    sess.selected_sheet = sheet
    sess.updated_at = datetime.utcnow()
    db.commit()
    return result


@router.post("/{session_id}/export")
def export(session_id: str, payload: PivotComputeRequest, db: Session = Depends(get_db)):
    sess = _get_session_or_404(db, session_id)
    sheet = payload.sheet_name or sess.selected_sheet or (sess.sheet_names[0] if sess.sheet_names else None)
    if not sheet:
        raise HTTPException(status_code=400, detail="Sheet belum dipilih")
    df = read_dataframe(sess.file_path, sheet_name=sheet)
    result = compute_pivot(df, payload.config.model_dump(), payload.options.model_dump())

    export_dir = settings.storage_path / "exports" / sess.id
    export_dir.mkdir(parents=True, exist_ok=True)
    name = f"pivot_{secrets.token_hex(4)}.xlsx"
    out_path = export_dir / name
    report_name = f"Pivot - {sess.original_filename}"
    export_pivot_excel(
        output_path=str(out_path),
        source_df=df,
        pivot_columns=result["columns"],
        pivot_rows=result["rows"],
        meta=result["meta"],
        report_name=report_name,
    )
    return FileResponse(
        path=str(out_path),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=f"pivot_{Path(sess.original_filename).stem}.xlsx",
    )
