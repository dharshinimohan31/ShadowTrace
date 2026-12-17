"""Investigation and case PDF report generation endpoints."""

import uuid

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import extract_client_ip, get_current_user
from app.db.models.auth import User
from app.db.session import get_db_session
from app.services.reports import generate_case_pdf, generate_investigation_pdf

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/investigation/{investigation_id}/pdf")
async def export_investigation_pdf(
    investigation_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> Response:
    """Generate and download a professional PDF report for an investigation."""
    pdf_bytes, filename = await generate_investigation_pdf(
        db,
        investigation_id=investigation_id,
        actor=current_user,
        ip_address=extract_client_ip(request),
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/case/{case_id}/pdf")
async def export_case_pdf(
    case_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> Response:
    """Generate and download a professional PDF report for a SOC case."""
    pdf_bytes, filename = await generate_case_pdf(
        db,
        case_id=case_id,
        actor=current_user,
        ip_address=extract_client_ip(request),
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
