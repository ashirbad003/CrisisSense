import re
from typing import Tuple, Dict, Any, List
from app.prompts.registry import prompt_registry
from app.schemas.schemas import ExtractedReportSchema

CRITICAL_KEYWORDS = {
    "trapped", "drowning", "collapse", "collapsed", "unconscious", "bleeding",
    "heart attack", "severe injury", "critical", "dying", "stuck on roof",
    "paani bhar", "doob", "bachao", "phanse", "bonna", "jol", "dubche", "critical",
    "help immediately", "sos", "urgent rescue"
}
HIGH_KEYWORDS = {
    "flood", "cyclone", "missing", "injured", "ambulance", "boat", "rescue",
    "elderly", "children", "baby", "pregnant", "stranded", "no food", "no water",
    "ghar toot", "ghayal", "ahoto", "sahajyo", "tufan", "ghurnijhor"
}
MEDIUM_KEYWORDS = {
    "power", "electricity", "road blocked", "tree fallen", "water shortage",
    "food shortage", "shelter", "damage", "network down", "khana", "pani"
}
LOW_KEYWORDS = {
    "minor", "safe now", "update", "resolved", "water receding", "info"
}

CATEGORY_KEYWORDS = {
    "flood": ["flood", "water", "drowning", "paani", "pani", "baarish", "jol", "bonna", "boat", "naav", "nouka"],
    "cyclone": ["cyclone", "storm", "wind", "tufan", "ghurnijhor", "hurricane"],
    "medical": ["medical", "injured", "injury", "bleeding", "ambulance", "hospital", "doctor", "ghayal", "ahoto", "chot"],
    "rescue": ["trapped", "rescue", "stranded", "collapse", "stuck", "bachao", "phanse", "sahajyo"],
    "missing_person": ["missing", "lost", "cannot find", "lapata", "khonj"],
    "infrastructure": ["road", "bridge", "power", "electricity", "tree", "building", "network"],
    "resource_shortage": ["food", "water", "shelter", "ration", "medicine", "khana", "khabar"],
}


def infer_category(text: str) -> str:
    lower = text.lower()
    for cat, kws in CATEGORY_KEYWORDS.items():
        if any(kw in lower for kw in kws):
            return cat
    return "other"


class PrioritizerAgent:
    name = "prioritizer"

    def run(self, extracted: ExtractedReportSchema, ai_unavailable: bool = False) -> Tuple[str, str, str, bool, Dict[str, Any]]:
        """
        Returns: (priority, category, reason, verification_required, meta)
        """
        prompt_meta = prompt_registry.get_prompt(self.name)
        text_lower = extracted.original_message.lower()
        category = infer_category(extracted.original_message)

        matched_critical = [kw for kw in CRITICAL_KEYWORDS if kw in text_lower]
        matched_high = [kw for kw in HIGH_KEYWORDS if kw in text_lower]
        matched_medium = [kw for kw in MEDIUM_KEYWORDS if kw in text_lower]
        matched_low = [kw for kw in LOW_KEYWORDS if kw in text_lower]

        missing_fields: List[str] = []
        if not extracted.location.raw_text and not extracted.location.normalized_name:
            missing_fields.append("location")
        if extracted.people_count is None:
            missing_fields.append("people_count")
        if extracted.injuries.reported is None:
            missing_fields.append("injuries")

        if ai_unavailable and not (matched_critical or matched_high or matched_medium or matched_low):
            priority = "unknown"
            reason = "AI unavailable and no explicit severity keywords matched; requires human triage."
            verification_required = True
        elif matched_critical or (extracted.injuries.reported is True and (extracted.injuries.count or 0) > 0):
            priority = "critical"
            evidence = ", ".join(matched_critical[:3]) if matched_critical else "reported injuries"
            reason = f"Classified CRITICAL based on explicit life-threatening evidence ({evidence})."
            verification_required = extracted.verification_required or bool(missing_fields)
        elif matched_high or extracted.urgency == "high":
            priority = "high"
            evidence = ", ".join(matched_high[:3]) if matched_high else "extracted urgency=high"
            reason = f"Classified HIGH based on urgent rescue/medical/vulnerability evidence ({evidence})."
            verification_required = extracted.verification_required or extracted.confidence < 0.7
        elif matched_medium or extracted.urgency == "medium":
            priority = "medium"
            evidence = ", ".join(matched_medium[:3]) if matched_medium else "extracted urgency=medium"
            reason = f"Classified MEDIUM based on infrastructure/resource impact ({evidence})."
            verification_required = extracted.verification_required or extracted.confidence < 0.7
        elif matched_low or extracted.urgency == "low":
            priority = "low"
            reason = "Classified LOW based on non-urgent/informational indicators."
            verification_required = extracted.verification_required
        else:
            priority = "unknown"
            reason = "Insufficient explicit evidence to classify severity; marked for human review."
            verification_required = True

        if missing_fields:
            reason += f" Missing fields: {', '.join(missing_fields)}."

        meta = {
            "agent_name": self.name,
            "prompt_version": prompt_meta["version"],
            "model_identifier": "rule-based-prioritizer",
            "validation_result": "valid",
            "output_summary": {"priority": priority, "category": category, "missing_fields": missing_fields},
        }
        return priority, category, reason, verification_required, meta


prioritizer_agent = PrioritizerAgent()
