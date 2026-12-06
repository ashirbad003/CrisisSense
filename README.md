# CrisisSense: AI Emergency Triage Command Center

**Tagline:** Turning Emergency Messages into Actionable Intelligence.

> **SAFETY DISCLAIMER:** CRISISSENSE IS A DECISION-SUPPORT PROTOTYPE. IT IS NOT A REAL EMERGENCY SERVICE. AI OUTPUTS REQUIRE HUMAN VERIFICATION.

## Problem Statement & Objective
During disasters (floods, cyclones, medical emergencies, infrastructure collapse), control rooms receive thousands of unstructured, multilingual, noisy citizen messages. CrisisSense converts these messages into a ranked, explainable, and human-verifiable action queue for disaster management operators.

## Features
- **Multilingual Extraction:** Supports English, Hindi, Romanized Hindi, Bengali, Romanized Bengali, mixed-language text, emojis, and typos.
- **Five-Agent AI Pipeline:** Extractor, Prioritizer, Deduper, Planner, and Auditor with versioned prompts (`prompts/v1/`).
- **Human Verification Center:** Mandatory `CONFIRM`, `EDIT`, and `REJECT` workflows with full audit trails—never silently overwriting AI output.
- **Safe Deduplication:** Never merges reports when location evidence is missing; preserves all original citizen messages.
- **Resource Planning:** AI-generated resource suggestions with explicit human-in-the-loop disclaimer (never auto-dispatches).
- **AI Failure Fallback:** Gracefully preserves original messages and marks `ai_unavailable` when Gemini is unreachable.
- **Bonus Features:** Simulate Night replay, Ground-Truth Trust & Accuracy Panel, Multilingual UI (EN/HI/BN), Browser Voice Input with manual fallback, and Verified-Only Leaflet Live Map.

## Technology Stack
- **Frontend:** Next.js 15, React 19, TypeScript, Tailwind CSS, Lucide React, Recharts, Leaflet
- **Backend:** Python 3.13, FastAPI, Pydantic, SQLAlchemy, Alembic
- **Database:** PostgreSQL (with SQLite fallback for local dev/testing)
- **AI:** Google Gemini API (`google-genai` SDK) with structured JSON output
- **Security:** JWT + RBAC, bcrypt, PII masking, XSS/SQLi/prompt-injection protection, rate limiting
- **Deployment:** Docker, Google Cloud Run

## Local Run Commands
### Backend
```bash
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```
### Frontend
```bash
cd frontend
npm run dev
```

## Testing
```bash
cd backend
.\.venv\Scripts\pytest.exe -v
```

## Cloud Run Deployment
1. Build & push backend and frontend containers using `docker/backend.Dockerfile` and `docker/frontend.Dockerfile`.
2. Deploy backend with `GEMINI_API_KEY`, `SECRET_KEY`, and `DATABASE_URL` (Cloud SQL PostgreSQL) as environment secrets.
3. Deploy frontend with `NEXT_PUBLIC_API_BASE_URL` pointing to the backend Cloud Run URL.
