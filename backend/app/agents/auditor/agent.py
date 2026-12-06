from typing import Tuple, Dict, Any, List
from app.prompts.registry import prompt_registry
from app.schemas.schemas import ExtractedReportSchema
from app.security.sanitizer import detect_prompt_injection


class AuditorAgent:
    name = "auditor"

    def run(
        self,
        extracted: ExtractedReportSchema,
        priority: str,
        verification_required: bool,
        ai_unavailable: bool,
    ) -> Tuple[bool, List[str], Dict[str, Any]]:
        """
        Audits extracted & prioritized output.
        Returns: (final_verification_required, audit_flags, meta)
        """
        prompt_meta = prompt_registry.get_prompt(self.name)
        flags: List[str] = []

        # 1. Prompt injection / XSS check
        is_injection, inj_reason = detect_prompt_injection(extracted.original_message)
        if is_injection:
            flags.append(f"SECURITY_FLAG: {inj_reason}")
            verification_required = True

        # 2. Confidence threshold check
        if extracted.confidence < 0.70:
            flags.append(f"LOW_CONFIDENCE: {extracted.confidence:.2f} < 0.70")
            verification_required = True

        # 3. Missing location check
        if not extracted.location.raw_text and not extracted.location.normalized_name:
            flags.append("MISSING_LOCATION")
            verification_required = True

        # 4. Coordinates must never be unverified
        if extracted.location.latitude is not None or extracted.location.longitude is not None:
            flags.append("UNVERIFIED_COORDINATES_STRIPPED")
            extracted.location.latitude = None
            extracted.location.longitude = None

        # 5. AI unavailable check
        if ai_unavailable:
            flags.append("AI_UNAVAILABLE_FALLBACK")
            verification_required = True

        # 6. Unknown priority check
        if priority == "unknown":
            flags.append("UNKNOWN_PRIORITY")
            verification_required = True

        meta = {
            "agent_name": self.name,
            "prompt_version": prompt_meta["version"],
            "model_identifier": "deterministic-auditor",
            "validation_result": "flagged" if flags else "valid",
            "output_summary": {
                "verification_required": verification_required,
                "flags": flags,
            },
        }
        return verification_required, flags, meta


auditor_agent = AuditorAgent()
