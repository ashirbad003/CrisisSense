from typing import List, Dict, Any, Tuple
from app.prompts.registry import prompt_registry
from app.schemas.schemas import ExtractedReportSchema

RESOURCE_RULES = [
    ("Rescue team", ["trapped", "stranded", "collapse", "rescue", "stuck", "bachao", "phanse"], "Required for physical extraction of trapped or stranded individuals."),
    ("Boat", ["flood", "water", "drowning", "paani", "jol", "bonna", "boat", "naav", "nouka"], "Watercraft needed for floodwater evacuation and access."),
    ("Medical team", ["injured", "injury", "bleeding", "medical", "ghayal", "ahoto", "chot"], "Medical personnel needed for trauma and emergency care."),
    ("Ambulance", ["ambulance", "unconscious", "heart", "critical", "hospital", "bleeding"], "Urgent medical transport to nearest hospital."),
    ("Drinking water", ["water shortage", "no water", "thirsty", "drinking water", "pani"], "Clean drinking water supply for affected citizens."),
    ("Food supplies", ["food", "hungry", "ration", "khana", "khabar", "starving"], "Emergency food rations for displaced or stranded people."),
    ("Emergency shelter", ["shelter", "homeless", "house collapsed", "ghar toot", "cyclone", "tufan"], "Temporary safe shelter for displaced families."),
]


class PlannerAgent:
    name = "planner"

    def run(
        self,
        extracted: ExtractedReportSchema,
        priority: str,
        category: str,
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Generates ranked AI resource suggestions. NEVER auto-dispatches.
        """
        prompt_meta = prompt_registry.get_prompt(self.name)
        text_lower = extracted.original_message.lower()
        suggestions: List[Dict[str, Any]] = []
        seen = set()

        for resource_type, keywords, base_reason in RESOURCE_RULES:
            if any(kw in text_lower for kw in keywords) or resource_type.lower() in [r.lower() for r in extracted.resources_needed]:
                if resource_type not in seen:
                    seen.add(resource_type)
                    conf = max(0.5, extracted.confidence) if extracted.confidence > 0 else 0.55
                    suggestions.append({
                        "resource_type": resource_type,
                        "priority": priority if priority != "unknown" else "medium",
                        "confidence": round(conf, 2),
                        "reason": f"AI Suggestion: {base_reason}",
                    })

        if not suggestions and priority in ("critical", "high"):
            suggestions.append({
                "resource_type": "Rescue team",
                "priority": priority,
                "confidence": 0.5,
                "reason": "AI Suggestion: High-severity report; standby rescue assessment recommended.",
            })

        meta = {
            "agent_name": self.name,
            "prompt_version": prompt_meta["version"],
            "model_identifier": "rule-based-planner",
            "validation_result": "valid",
            "output_summary": {"suggested_count": len(suggestions)},
        }
        return suggestions, meta


planner_agent = PlannerAgent()
