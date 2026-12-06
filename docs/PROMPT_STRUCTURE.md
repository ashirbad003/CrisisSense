# Prompt Structure & Versioning
Prompts are stored in `backend/app/prompts/v1/` (`extractor.txt`, `prioritizer.txt`, `deduper.txt`, `planner.txt`, `auditor.txt`) and loaded via `PromptRegistry` with SHA-256 template hashing.
All prompts instruct the model to treat citizen messages strictly as **UNTRUSTED DATA**.
