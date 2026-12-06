# CrisisSense Architecture
- **Frontend (`frontend/`):** Next.js 15 App Router, React 19, TypeScript, Tailwind CSS, Recharts, Leaflet.
- **Backend (`backend/`):** FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic migrations.
- **Database:** PostgreSQL (production) / SQLite (local dev & Pytest).
- **AI Pipeline:** 5 modular agents (Extractor, Prioritizer, Deduper, Planner, Auditor) with versioned prompts (`prompts/v1/`).
