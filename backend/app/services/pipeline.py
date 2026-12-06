import uuid
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from app.agents.extractor.agent import extractor_agent
from app.agents.prioritizer.agent import prioritizer_agent
from app.agents.deduper.agent import deduper_agent
from app.agents.planner.agent import planner_agent
from app.agents.auditor.agent import auditor_agent
from app.models.models import (
    Incident,
    OriginalReport,
    ExtractedReport,
    DuplicateRelationship,
    ResourceSuggestion,
    AIProcessingLog,
    AgentExecutionRecord,
    AuditLog,
)
from app.security.sanitizer import mask_pii


def process_single_report(
    db: Session,
    message: str,
    source_channel: str = "web",
    user_id: int | None = None,
) -> Dict[str, Any]:
    report_id = f"RPT-{uuid.uuid4().hex[:10].upper()}"
    masked_msg = mask_pii(message)

    # 1. Extractor Agent
    extracted, ext_meta = extractor_agent.run(report_id=report_id, message=message)
    ai_unavailable = ext_meta["ai_unavailable"]

    # 2. Prioritizer Agent
    priority, category, prio_reason, verif_req, prio_meta = prioritizer_agent.run(
        extracted=extracted, ai_unavailable=ai_unavailable
    )

    # 3. Auditor Agent
    final_verif_req, audit_flags, aud_meta = auditor_agent.run(
        extracted=extracted,
        priority=priority,
        verification_required=verif_req,
        ai_unavailable=ai_unavailable,
    )

    # 4. Deduper Agent
    existing_incidents = db.query(Incident).order_by(Incident.created_at.desc()).limit(100).all()
    existing_reports_map: Dict[str, List[OriginalReport]] = {}
    for inc in existing_incidents:
        existing_reports_map[inc.id] = inc.reports

    matched_inc_id, sim_score, dup_status, dup_reason, dedup_meta = deduper_agent.run(
        report_id=report_id,
        message=message,
        location_normalized=extracted.location.normalized_name or extracted.location.raw_text,
        category=category,
        existing_incidents=existing_incidents,
        existing_reports_map=existing_reports_map,
    )

    # 5. Planner Agent
    suggestions, plan_meta = planner_agent.run(
        extracted=extracted, priority=priority, category=category
    )

    # Persist in DB
    if dup_status == "confirmed" and matched_inc_id:
        incident = db.query(Incident).filter(Incident.id == matched_inc_id).first()
        incident_id = incident.id
    else:
        incident_id = f"INC-{uuid.uuid4().hex[:8].upper()}"
        full_reason = f"{prio_reason} {extracted.reason}".strip()
        if audit_flags:
            full_reason += f" [Audit: {', '.join(audit_flags)}]"

        incident = Incident(
            id=incident_id,
            category=category,
            priority=priority,
            status="pending_verification" if final_verif_req else "confirmed",
            verification_required=final_verif_req,
            confidence=extracted.confidence,
            reason=full_reason,
            people_count=extracted.people_count,
            injuries_reported=extracted.injuries.reported,
            injuries_count=extracted.injuries.count,
            injuries_details=extracted.injuries.details,
            resources_needed=extracted.resources_needed or [s["resource_type"] for s in suggestions],
            location_raw=extracted.location.raw_text,
            location_normalized=extracted.location.normalized_name,
            latitude=None,
            longitude=None,
            location_verified=False,
            ai_unavailable=ai_unavailable,
        )
        db.add(incident)
        db.flush()

        for s in suggestions:
            db.add(
                ResourceSuggestion(
                    incident_id=incident_id,
                    resource_type=s["resource_type"],
                    priority=s["priority"],
                    confidence=s["confidence"],
                    reason=s["reason"],
                )
            )

    orig = OriginalReport(
        report_id=report_id,
        incident_id=incident_id,
        original_message=message,
        masked_message=masked_msg,
        language=extracted.language,
        source_channel=source_channel,
    )
    db.add(orig)
    db.flush()

    db.add(
        ExtractedReport(
            original_report_id=orig.id,
            raw_json=extracted.model_dump(),
            model_identifier=ext_meta["model_identifier"],
            prompt_version=ext_meta["prompt_version"],
            confidence=extracted.confidence,
            is_fallback=ai_unavailable,
        )
    )

    if matched_inc_id and dup_status in ("confirmed", "pending_review"):
        db.add(
            DuplicateRelationship(
                primary_incident_id=matched_inc_id,
                duplicate_report_id=report_id,
                similarity_score=sim_score,
                location_match=True,
                status=dup_status,
                reason=dup_reason,
            )
        )

    db.add(
        AIProcessingLog(
            report_id=report_id,
            model_identifier=ext_meta["model_identifier"],
            status="fallback" if ai_unavailable else "success",
            latency_ms=ext_meta["latency_ms"],
            error_message=ext_meta["error_message"],
        )
    )

    for meta in (ext_meta, prio_meta, dedup_meta, plan_meta, aud_meta):
        db.add(
            AgentExecutionRecord(
                report_id=report_id,
                agent_name=meta["agent_name"],
                prompt_version=meta["prompt_version"],
                model_identifier=meta["model_identifier"],
                validation_result=meta["validation_result"],
                output_summary=meta.get("output_summary", {}),
            )
        )

    db.add(
        AuditLog(
            user_id=user_id,
            action="process_report",
            resource_type="incident",
            resource_id=incident_id,
            details={"report_id": report_id, "ai_unavailable": ai_unavailable, "dup_status": dup_status},
        )
    )

    db.commit()
    db.refresh(incident)

    return {
        "report_id": report_id,
        "incident_id": incident_id,
        "duplicate_status": dup_status,
        "ai_unavailable": ai_unavailable,
        "extracted": extracted.model_dump(),
        "priority": incident.priority,
        "category": incident.category,
        "verification_required": incident.verification_required,
        "audit_flags": audit_flags,
        "resource_suggestions": suggestions,
    }
