import re
from typing import Tuple, Dict, Any
from app.prompts.registry import prompt_registry
from app.schemas.schemas import ExtractedReportSchema, LocationSchema, InjurySchema
from app.services.gemini_client import gemini_client

DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
BENGALI_RE = re.compile(r"[\u0980-\u09FF]")
ROMAN_HINDI_WORDS = {"paani", "pani", "madad", "bachao", "baarish", "barish", "ghar", "log", "fas", "phanse", "doob", "chot", "ghayal", "khana", "naav"}
ROMAN_BENGALI_WORDS = {"jol", "bonna", "sahajyo", "bachao", "bari", "manush", "ache", "khabar", "nouka", "chot", "ahoto", "tufan", "ghurnijhor"}


def detect_language_deterministic(text: str) -> str:
    has_dev = bool(DEVANAGARI_RE.search(text))
    has_ben = bool(BENGALI_RE.search(text))
    has_lat = bool(re.search(r"[a-zA-Z]", text))
    words = set(re.findall(r"[a-zA-Z]+", text.lower()))

    if has_dev and has_lat:
        return "Mixed (Hindi/English)"
    if has_ben and has_lat:
        return "Mixed (Bengali/English)"
    if has_dev:
        return "Hindi"
    if has_ben:
        return "Bengali"
    if words & ROMAN_HINDI_WORDS:
        return "Romanized Hindi"
    if words & ROMAN_BENGALI_WORDS:
        return "Romanized Bengali"
    if has_lat:
        return "English"
    return "unknown"


class ExtractorAgent:
    name = "extractor"

    def run(self, report_id: str, message: str) -> Tuple[ExtractedReportSchema, Dict[str, Any]]:
        prompt_meta = prompt_registry.get_prompt(self.name)
        extracted, ai_unavailable, latency_ms, error_msg = gemini_client.extract_structured(
            report_id=report_id,
            message=message,
            system_prompt=prompt_meta["content"],
        )

        if extracted is not None:
            # Enforce strict non-invention: coordinates must be null unless verified
            extracted.location.latitude = None
            extracted.location.longitude = None
            meta = {
                "agent_name": self.name,
                "prompt_version": prompt_meta["version"],
                "model_identifier": gemini_client.model,
                "validation_result": "valid",
                "ai_unavailable": False,
                "latency_ms": round(latency_ms, 2),
                "error_message": None,
            }
            return extracted, meta

        # Graceful fallback: preserve original message, do NOT invent location/people/injuries
        lang = detect_language_deterministic(message)
        fallback = ExtractedReportSchema(
            report_id=report_id,
            original_message=message,
            language=lang,
            location=LocationSchema(raw_text=None, normalized_name=None, latitude=None, longitude=None),
            people_count=None,
            injuries=InjurySchema(reported=None, count=None, details=None),
            resources_needed=[],
            urgency="unknown",
            confidence=0.0,
            reason="AI extraction unavailable; preserved original message for manual operator entry.",
            verification_required=True,
        )
        meta = {
            "agent_name": self.name,
            "prompt_version": prompt_meta["version"],
            "model_identifier": "fallback-unavailable",
            "validation_result": "fallback",
            "ai_unavailable": True,
            "latency_ms": round(latency_ms, 2),
            "error_message": error_msg,
        }
        return fallback, meta


extractor_agent = ExtractorAgent()
