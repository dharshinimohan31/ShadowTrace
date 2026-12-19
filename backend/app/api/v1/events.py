"""Security event upload, explorer query, import history, and synthetic sample dataset endpoints."""

from pathlib import Path
from typing import Literal
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import extract_client_ip, get_current_user
from app.db.models.auth import User
from app.db.session import get_db_session
from app.engine.ingestion.service import (
    ingest_dataset_file,
    list_import_history,
    query_security_events,
    to_event_item,
)
from app.schemas.events import (
    DatasetImportResponse,
    ImportHistoryItem,
    PaginatedSecurityEvents,
    SecurityEventItem,
)

router = APIRouter(prefix="/events", tags=["Security Events"])

SAMPLE_DIR = Path(__file__).resolve().parents[4] / "data" / "sample"
SAMPLE_FILES = {
    "wave1": ("synthetic_identity_events_wave1.csv", "text/csv"),
    "wave2": ("synthetic_identity_events_wave2.json", "application/json"),
}


@router.post("/upload", response_model=DatasetImportResponse, status_code=status.HTTP_201_CREATED)
async def upload_events_dataset(
    request: Request,
    file: UploadFile = File(...),
    is_synthetic: bool = Form(default=True),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> DatasetImportResponse:
    """Upload, validate, normalize, deduplicate, and store a CSV or JSON security log file."""
    settings = get_settings()
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024

    if not file.filename:
        raise HTTPException(status_code=400, detail="Uploaded file must have a filename.")

    content = await file.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=getattr(status, "HTTP_413_CONTENT_TOO_LARGE", 413),
            detail=f"File exceeds maximum allowed upload limit of {settings.MAX_UPLOAD_MB} MB.",
        )

    try:
        return await ingest_dataset_file(
            db,
            filename=file.filename,
            content=content,
            actor=current_user,
            is_synthetic=is_synthetic,
            ip_address=extract_client_ip(request),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("", response_model=PaginatedSecurityEvents)
async def list_events(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    search: str | None = Query(default=None, max_length=128),
    event_type: str | None = Query(default=None, max_length=64),
    outcome: str | None = Query(default=None, max_length=32),
    dataset_id: uuid.UUID | None = Query(default=None),
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> PaginatedSecurityEvents:
    """Search and paginate normalized security events."""
    items, total = await query_security_events(
        db,
        limit=limit,
        offset=offset,
        search=search,
        event_type=event_type,
        outcome=outcome,
        dataset_id=dataset_id,
    )
    return PaginatedSecurityEvents(
        items=[to_event_item(ev) for ev in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/imports/history", response_model=list[ImportHistoryItem])
async def get_import_history(
    limit: int = Query(default=25, ge=1, le=100),
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> list[ImportHistoryItem]:
    """List previous dataset imports and validation counts."""
    datasets = await list_import_history(db, limit=limit)
    return [
        ImportHistoryItem(
            id=d.id,
            filename=d.filename,
            file_format=d.file_format,
            total_rows=d.total_rows,
            inserted_rows=d.inserted_rows,
            duplicate_rows=d.duplicate_rows,
            invalid_rows=d.invalid_rows,
            is_synthetic=d.is_synthetic,
            created_at=d.created_at,
        )
        for d in datasets
    ]


@router.get("/sample-dataset/{wave}")
async def download_sample_dataset(
    wave: Literal["wave1", "wave2"],
    _user: User = Depends(get_current_user),
) -> FileResponse:
    """Download a clearly labeled synthetic sample security dataset."""
    filename, media_type = SAMPLE_FILES[wave]
    path = SAMPLE_DIR / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Sample dataset file not found.")
    return FileResponse(path=path, media_type=media_type, filename=filename)


@router.post("/sample-dataset/{wave}/load", response_model=DatasetImportResponse)
async def load_sample_dataset(
    wave: Literal["wave1", "wave2"],
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> DatasetImportResponse:
    """Ingest a built-in synthetic sample dataset directly into PostgreSQL."""
    filename, _ = SAMPLE_FILES[wave]
    path = SAMPLE_DIR / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Sample dataset file not found.")
    content = path.read_bytes()
    return await ingest_dataset_file(
        db,
        filename=filename,
        content=content,
        actor=current_user,
        is_synthetic=True,
        ip_address=extract_client_ip(request),
    )


@router.get("/accounts/list")
async def list_accounts_summary(
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> list[dict[str, object]]:
    """List normalized accounts available for investigation."""
    from sqlalchemy import select
    from app.db.models.events import Account

    accounts = list(
        (await db.execute(select(Account).order_by(Account.sensitivity_score.desc(), Account.username.asc())))
        .scalars()
        .all()
    )
    return [
        {
            "id": str(a.id),
            "username": a.username,
            "department": a.department,
            "privilege_tier": a.privilege_tier,
            "sensitivity_score": a.sensitivity_score,
        }
        for a in accounts
    ]


@router.get("/{event_id}", response_model=SecurityEventItem)
async def get_event_detail(
    event_id: uuid.UUID,
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> SecurityEventItem:
    """Inspect a single normalized security event."""
    from sqlalchemy import select
    from app.db.models.events import SecurityEvent

    ev = (
        await db.execute(select(SecurityEvent).where(SecurityEvent.id == event_id))
    ).scalar_one_or_none()
    if ev is None:
        raise HTTPException(status_code=404, detail="Security event not found.")
    return to_event_item(ev)
