import difflib
from typing import Optional, Tuple, Dict, Any, List
from app.prompts.registry import prompt_registry
from app.models.models import Incident, OriginalReport


class DeduperAgent:
    name = "deduper"

    def run(
        self,
        report_id: str,
        message: str,
        location_normalized: Optional[str],
        category: str,
        existing_incidents: List[Incident],
        existing_reports_map: Dict[str, List[OriginalReport]],
    ) -> Tuple[Optional[str], float, str, str, Dict[str, Any]]:
        """
        Returns: (matched_incident_id_or_none, similarity_score, status, reason, meta)
        CRITICAL RULE: Never automatically merge two reports if location evidence is missing.
        """
        prompt_meta = prompt_registry.get_prompt(self.name)

        if not location_normalized or not location_normalized.strip():
            meta = {
                "agent_name": self.name,
                "prompt_version": prompt_meta["version"],
                "model_identifier": "conservative-deduper",
                "validation_result": "valid",
                "output_summary": {"action": "no_merge_missing_location"},
            }
            return None, 0.0, "no_match", "Location evidence missing; automatic merge prohibited.", meta

        loc_norm = location_normalized.strip().lower()
        best_incident_id = None
        best_score = 0.0

        for inc in existing_incidents:
            if not inc.location_normalized:
                continue
            inc_loc = inc.location_normalized.strip().lower()
            loc_sim = difflib.SequenceMatcher(None, loc_norm, inc_loc).ratio()
            if loc_sim < 0.80:
                continue

            if inc.category != category and inc.category != "other" and category != "other":
                continue

            reports = existing_reports_map.get(inc.id, [])
            msg_sims = [
                difflib.SequenceMatcher(None, message.lower(), r.original_message.lower()).ratio()
                for r in reports
            ]
            max_msg_sim = max(msg_sims) if msg_sims else 0.0
            combined = 0.5 * loc_sim + 0.5 * max_msg_sim
            if combined > best_score:
                best_score = combined
                best_incident_id = inc.id

        if best_incident_id and best_score >= 0.78:
            status = "confirmed"
            reason = f"Matched incident {best_incident_id} on location '{location_normalized}', category '{category}', and content similarity ({best_score:.2f})."
        elif best_incident_id and best_score >= 0.58:
            status = "pending_review"
            reason = f"Potential duplicate of {best_incident_id} (score {best_score:.2f}); flagged for human review."
        else:
            best_incident_id = None
            status = "no_match"
            reason = "No conservative duplicate match found."

        meta = {
            "agent_name": self.name,
            "prompt_version": prompt_meta["version"],
            "model_identifier": "conservative-deduper",
            "validation_result": "valid",
            "output_summary": {"matched_incident_id": best_incident_id, "score": round(best_score, 3), "status": status},
        }
        return best_incident_id, round(best_score, 3), status, reason, meta


deduper_agent = DeduperAgent()
