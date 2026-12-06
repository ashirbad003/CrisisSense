# CrisisSense Five-Agent AI Pipeline
1. **Extractor:** Server-side Gemini structured JSON extraction with deterministic multilingual fallback (`ai_unavailable=True`).
2. **Prioritizer:** Evidence-based severity classification (`critical`, `high`, `medium`, `low`, `unknown`).
3. **Deduper:** Conservative incident-level deduplication; **never** merges without location evidence.
4. **Planner:** AI-generated resource suggestions; **never** auto-dispatches.
5. **Auditor:** Confidence threshold (< 0.70), missing-field, coordinate-stripping, and prompt-injection checks.
