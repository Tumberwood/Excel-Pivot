from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from datetime import datetime
import asyncio
from pathlib import Path

from app.core.config import get_settings
from app.db.session import engine, Base, SessionLocal
from app.models.models import UploadSession  # noqa: F401 ensure models imported
from app.api.uploads import router as uploads_router
from app.api.pivot import router as pivot_router
from app.api.reports import router as reports_router

settings = get_settings()


async def cleanup_loop():
    """Periodically remove expired sessions and their files."""
    from app.utils.files import delete_session_files
    while True:
        try:
            db = SessionLocal()
            try:
                now = datetime.utcnow()
                expired = db.query(UploadSession).filter(UploadSession.expires_at != None, UploadSession.expires_at < now).all()  # noqa: E711
                for sess in expired:
                    delete_session_files(sess.id)
                    # also remove exports
                    export_dir = settings.storage_path / "exports" / sess.id
                    if export_dir.exists():
                        for p in export_dir.glob("*"):
                            try:
                                p.unlink()
                            except Exception:
                                pass
                        try:
                            export_dir.rmdir()
                        except Exception:
                            pass
                    db.delete(sess)
                if expired:
                    db.commit()
            finally:
                db.close()
        except Exception:
            # never crash the app because of cleanup
            pass
        await asyncio.sleep(60 * 30)  # every 30 minutes


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables if they don't exist (dev convenience; Alembic still provided)
    try:
        Base.metadata.create_all(bind=engine)
    except Exception as e:
        # DB may not be ready; app can still start and show clear error on requests
        print(f"[startup] DB init skipped: {e}")
    task = asyncio.create_task(cleanup_loop())
    yield
    task.cancel()


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(uploads_router)
app.include_router(pivot_router)
app.include_router(reports_router)


@app.get("/api/health")
def health():
    db_ok = True
    db_error = None
    try:
        with engine.connect() as conn:
            conn.exec_driver_sql("SELECT 1")
    except Exception as e:
        db_ok = False
        db_error = str(e)
    return {
        "status": "ok",
        "app": settings.app_name,
        "env": settings.app_env,
        "db": {"ok": db_ok, "error": db_error},
    }
