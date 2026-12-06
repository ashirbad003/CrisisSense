from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.models import User
from app.schemas.schemas import ReportInput, BulkReportInput
from app.security.auth import require_role
from app.services.pipeline import process_single_report

router = APIRouter(prefix="/api/v1/reports", tags=["Reports"])


@router.post("/process")
def process_report(
    payload: ReportInput,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin", "operator"])),
):
    return process_single_report(
        db=db,
        message=payload.message,
        source_channel=payload.source_channel,
        user_id=current_user.id,
    )


@router.post("/bulk-process")
def bulk_process_reports(
    payload: BulkReportInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin", "operator"])),
):
    results = []
    for item in payload.messages:
        res = process_single_report(
            db=db,
            message=item.message,
            source_channel=item.source_channel,
            user_id=current_user.id,
        )
        results.append(res)
    return {"processed_count": len(results), "results": results}
