from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime

from app.db.session import get_db
from app.models.models import PivotReport, PivotReportHistory, UploadSession
from app.schemas.schemas import PivotReportCreate, PivotReportUpdate, PivotReportOut, PivotReportHistoryOut

router = APIRouter(prefix="/api/reports", tags=["reports"])


def _get_report_or_404(db: Session, report_id: str) -> PivotReport:
    report = db.get(PivotReport, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report tidak ditemukan")
    return report


@router.post("", response_model=PivotReportOut)
def create_report(payload: PivotReportCreate, db: Session = Depends(get_db)):
    sess = db.get(UploadSession, payload.upload_session_id)
    if not sess:
        raise HTTPException(status_code=404, detail="Upload session tidak ditemukan")
    report = PivotReport(
        upload_session_id=payload.upload_session_id,
        name=payload.name.strip() or "Untitled Report",
        description=payload.description,
        pivot_config=payload.pivot_config.model_dump(),
        options=payload.options.model_dump(),
    )
    db.add(report)
    db.flush()
    db.add(PivotReportHistory(
        report_id=report.id,
        pivot_config=report.pivot_config,
        options=report.options,
        note="Created",
    ))
    db.commit()
    db.refresh(report)
    return report


@router.get("", response_model=list[PivotReportOut])
def list_reports(upload_session_id: str | None = None, db: Session = Depends(get_db)):
    q = db.query(PivotReport)
    if upload_session_id:
        q = q.filter(PivotReport.upload_session_id == upload_session_id)
    return q.order_by(PivotReport.updated_at.desc()).limit(100).all()


@router.get("/{report_id}", response_model=PivotReportOut)
def get_report(report_id: str, db: Session = Depends(get_db)):
    return _get_report_or_404(db, report_id)


@router.put("/{report_id}", response_model=PivotReportOut)
def update_report(report_id: str, payload: PivotReportUpdate, db: Session = Depends(get_db)):
    report = _get_report_or_404(db, report_id)
    changed = False
    if payload.name is not None:
        report.name = payload.name.strip() or report.name
        changed = True
    if payload.description is not None:
        report.description = payload.description
        changed = True
    if payload.pivot_config is not None:
        report.pivot_config = payload.pivot_config.model_dump()
        changed = True
    if payload.options is not None:
        report.options = payload.options.model_dump()
        changed = True
    if changed:
        report.updated_at = datetime.utcnow()
        db.add(PivotReportHistory(
            report_id=report.id,
            pivot_config=report.pivot_config,
            options=report.options,
            note="Updated",
        ))
        db.commit()
        db.refresh(report)
    return report


@router.delete("/{report_id}")
def delete_report(report_id: str, db: Session = Depends(get_db)):
    report = _get_report_or_404(db, report_id)
    db.delete(report)
    db.commit()
    return {"ok": True}


@router.get("/{report_id}/history", response_model=list[PivotReportHistoryOut])
def get_report_history(report_id: str, db: Session = Depends(get_db)):
    _get_report_or_404(db, report_id)
    return (
        db.query(PivotReportHistory)
        .filter(PivotReportHistory.report_id == report_id)
        .order_by(PivotReportHistory.created_at.desc())
        .limit(50)
        .all()
    )
