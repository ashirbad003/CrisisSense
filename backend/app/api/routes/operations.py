from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.models import (
    Incident,
    OriginalReport,
    ResourceSuggestion,
    SimulationSession,
    LabelledTestCase,
    User,
)
from app.security.auth import get_current_user, require_role
from app.services.gemini_client import gemini_client
from app.agents.extractor.agent import extractor_agent
from app.agents.prioritizer.agent import prioritizer_agent
from app.agents.auditor.agent import auditor_agent

router = APIRouter(prefix="/api/v1", tags=["Operations"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    return {
        "status": "ok",
        "service": "CrisisSense Backend",
        "gemini_configured": gemini_client.is_configured,
    }


@router.get("/resources/suggestions")
def get_resource_suggestions(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    suggestions = (
        db.query(ResourceSuggestion)
        .order_by(ResourceSuggestion.created_at.desc())
        .limit(100)
        .all()
    )
    return {
        "disclaimer": "Resource recommendations are AI-generated suggestions. Final deployment decisions must be made by authorized emergency personnel.",
        "items": [
            {
                "id": s.id,
                "incident_id": s.incident_id,
                "resource_type": s.resource_type,
                "priority": s.priority,
                "confidence": s.confidence,
                "reason": s.reason,
                "created_at": s.created_at,
            }
            for s in suggestions
        ],
    }


@router.get("/analytics/overview")
def get_analytics_overview(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    total_reports = db.query(OriginalReport).count()
    incidents = db.query(Incident).all()
    critical_count = sum(1 for i in incidents if i.priority == "critical" and i.status != "rejected")
    high_count = sum(1 for i in incidents if i.priority == "high" and i.status != "rejected")
    pending_verif = sum(1 for i in incidents if i.verification_required and i.status == "pending_verification")
    confirmed_count = sum(1 for i in incidents if i.status in ("confirmed", "edited"))
    rejected_count = sum(1 for i in incidents if i.status == "rejected")
    active_suggestions = db.query(ResourceSuggestion).count()

    by_category = {}
    by_priority = {"critical": 0, "high": 0, "medium": 0, "low": 0, "unknown": 0}
    for i in incidents:
        by_category[i.category] = by_category.get(i.category, 0) + 1
        p = i.priority if i.priority in by_priority else "unknown"
        by_priority[p] += 1

    return {
        "total_reports": total_reports,
        "critical_incidents": critical_count,
        "high_priority": high_count,
        "pending_verification": pending_verif,
        "confirmed_incidents": confirmed_count,
        "rejected_reports": rejected_count,
        "active_resource_suggestions": active_suggestions,
        "by_category": by_category,
        "by_priority": by_priority,
    }


@router.get("/trust/metrics")
def get_trust_metrics(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    cases = db.query(LabelledTestCase).all()
    total = len(cases)
    if total == 0:
        return {
            "evaluated_cases": 0,
            "ground_truth_available": False,
            "metrics": None,
            "note": "No labelled test cases found in database.",
        }

    lang_correct = 0
    urg_correct = 0
    verif_correct = 0
    loc_correct = 0
    people_correct = 0
    unsupported_count = 0

    for idx, c in enumerate(cases):
        ext, meta = extractor_agent.run(f"EVAL-{idx}", c.message)
        prio, _, _, verif_req, _ = prioritizer_agent.run(ext, meta["ai_unavailable"])
        final_verif, _, _ = auditor_agent.run(ext, prio, verif_req, meta["ai_unavailable"])

        if ext.language.lower() == c.expected_language.lower():
            lang_correct += 1
        if prio.lower() == c.expected_urgency.lower():
            urg_correct += 1
        if final_verif == c.expected_verification_required:
            verif_correct += 1
        ext_loc = (ext.location.normalized_name or ext.location.raw_text or "").lower()
        exp_loc = (c.expected_location or "").lower()
        if ext_loc == exp_loc:
            loc_correct += 1
        elif c.expected_location is None and ext_loc != "":
            unsupported_count += 1
        if ext.people_count == c.expected_people_count:
            people_correct += 1
        elif c.expected_people_count is None and ext.people_count is not None:
            unsupported_count += 1

    incidents = db.query(Incident).all()
    human_reviewed = sum(1 for i in incidents if i.status in ("confirmed", "edited", "rejected"))
    unreviewed = sum(1 for i in incidents if i.status == "pending_verification")

    return {
        "evaluated_cases": total,
        "ground_truth_available": True,
        "metrics": {
            "language_detection_accuracy": round(lang_correct / total, 4),
            "location_extraction_precision": round(loc_correct / total, 4),
            "people_count_accuracy": round(people_correct / total, 4),
            "urgency_classification_accuracy": round(urg_correct / total, 4),
            "verification_flag_accuracy": round(verif_correct / total, 4),
            "unsupported_information_rate": round(unsupported_count / total, 4),
        },
        "operational_breakdown": {
            "human_reviewed_reports": human_reviewed,
            "unreviewed_predictions": unreviewed,
        },
    }


@router.post("/simulation/start")
def start_simulation(
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["admin", "operator"])),
):
    sim = db.query(SimulationSession).first()
    if not sim:
        sim = SimulationSession(status="running", current_index=0, total_messages=10)
        db.add(sim)
    else:
        sim.status = "running"
    db.commit()
    return {"status": sim.status, "current_index": sim.current_index, "total_messages": sim.total_messages}


@router.post("/simulation/pause")
def pause_simulation(
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["admin", "operator"])),
):
    sim = db.query(SimulationSession).first()
    if sim:
        sim.status = "paused"
        db.commit()
    return {"status": sim.status if sim else "idle"}


@router.post("/simulation/reset")
def reset_simulation(
    db: Session = Depends(get_db),
    _: User = Depends(require_role(["admin", "operator"])),
):
    sim = db.query(SimulationSession).first()
    if sim:
        sim.status = "idle"
        sim.current_index = 0
        db.commit()
    return {"status": "idle", "current_index": 0}
