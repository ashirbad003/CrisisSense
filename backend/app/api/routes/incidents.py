from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.models import Incident, User, VerificationRecord, AuditLog
from app.schemas.schemas import (
    IncidentEditRequest,
    IncidentRejectRequest,
    IncidentConfirmRequest,
)
from app.security.auth import get_current_user, require_role

router = APIRouter(prefix="/api/v1/incidents", tags=["Incidents"])

PRIORITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "unknown": 4}


def serialize_incident(inc: Incident) -> dict:
    first_report = inc.reports[0] if inc.reports else None
    return {
        "id": inc.id,
        "category": inc.category,
        "priority": inc.priority,
        "status": inc.status,
        "verification_required": inc.verification_required,
        "confidence": inc.confidence,
        "reason": inc.reason,
        "people_count": inc.people_count,
        "injuries_reported": inc.injuries_reported,
        "injuries_count": inc.injuries_count,
        "injuries_details": inc.injuries_details,
        "resources_needed": inc.resources_needed or [],
        "location_raw": inc.location_raw,
        "location_normalized": inc.location_normalized,
        "latitude": inc.latitude,
        "longitude": inc.longitude,
        "location_verified": inc.location_verified,
        "ai_unavailable": inc.ai_unavailable,
        "created_at": inc.created_at,
        "updated_at": inc.updated_at,
        "original_message": first_report.original_message if first_report else None,
        "masked_message": first_report.masked_message if first_report else None,
        "language": first_report.language if first_report else "unknown",
        "report_count": len(inc.reports),
    }


@router.get("")
def list_incidents(
    priority: Optional[str] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = db.query(Incident)
    if priority:
        q = q.filter(Incident.priority == priority)
    if status:
        q = q.filter(Incident.status == status)
    if search:
        like = f"%{search}%"
        q = q.filter(
            (Incident.id.ilike(like))
            | (Incident.reason.ilike(like))
            | (Incident.location_normalized.ilike(like))
            | (Incident.category.ilike(like))
        )
    total = q.count()
    items = q.order_by(Incident.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [serialize_incident(i) for i in items],
    }


@router.get("/queue")
def get_priority_queue(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    incidents = db.query(Incident).filter(Incident.status != "rejected").all()
    grouped = {"critical": [], "high": [], "medium": [], "low": [], "unknown": []}
    for inc in incidents:
        bucket = inc.priority if inc.priority in grouped else "unknown"
        grouped[bucket].append(serialize_incident(inc))
    return grouped


@router.get("/{incident_id}")
def get_incident(
    incident_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")
    data = serialize_incident(inc)
    data["reports"] = [
        {
            "report_id": r.report_id,
            "masked_message": r.masked_message,
            "language": r.language,
            "source_channel": r.source_channel,
            "created_at": r.created_at,
        }
        for r in inc.reports
    ]
    data["verifications"] = [
        {
            "id": v.id,
            "action": v.action,
            "reason": v.reason,
            "previous_state": v.previous_state,
            "new_state": v.new_state,
            "created_at": v.created_at,
        }
        for v in inc.verifications
    ]
    return data


@router.post("/{incident_id}/confirm")
def confirm_incident(
    incident_id: str,
    payload: IncidentConfirmRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin", "operator"])),
):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")

    prev = {"status": inc.status, "verification_required": inc.verification_required}
    inc.status = "confirmed"
    inc.verification_required = False

    db.add(
        VerificationRecord(
            incident_id=inc.id,
            operator_id=current_user.id,
            action="confirm",
            previous_state=prev,
            new_state={"status": "confirmed", "verification_required": False},
            reason=payload.notes,
        )
    )
    db.add(
        AuditLog(
            user_id=current_user.id,
            action="confirm_incident",
            resource_type="incident",
            resource_id=inc.id,
            details={"notes": payload.notes},
        )
    )
    db.commit()
    return {"status": "confirmed", "incident_id": inc.id}


@router.post("/{incident_id}/edit")
@router.patch("/{incident_id}")
def edit_incident(
    incident_id: str,
    payload: IncidentEditRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin", "operator"])),
):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")

    updates = payload.model_dump(exclude_unset=True)
    prev = {k: getattr(inc, k) for k in updates.keys() if hasattr(inc, k)}
    for k, v in updates.items():
        if hasattr(inc, k):
            setattr(inc, k, v)
    inc.status = "edited"
    inc.verification_required = False

    db.add(
        VerificationRecord(
            incident_id=inc.id,
            operator_id=current_user.id,
            action="edit",
            previous_state=prev,
            new_state=updates,
            reason="Operator edited extracted fields",
        )
    )
    db.add(
        AuditLog(
            user_id=current_user.id,
            action="edit_incident",
            resource_type="incident",
            resource_id=inc.id,
            details={"updated_fields": list(updates.keys())},
        )
    )
    db.commit()
    return {"status": "edited", "incident_id": inc.id}


@router.post("/{incident_id}/reject")
def reject_incident(
    incident_id: str,
    payload: IncidentRejectRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin", "operator"])),
):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")

    prev = {"status": inc.status, "verification_required": inc.verification_required}
    inc.status = "rejected"
    inc.verification_required = False

    db.add(
        VerificationRecord(
            incident_id=inc.id,
            operator_id=current_user.id,
            action="reject",
            previous_state=prev,
            new_state={"status": "rejected"},
            reason=payload.reason,
        )
    )
    db.add(
        AuditLog(
            user_id=current_user.id,
            action="reject_incident",
            resource_type="incident",
            resource_id=inc.id,
            details={"reason": payload.reason},
        )
    )
    db.commit()
    return {"status": "rejected", "incident_id": inc.id}
