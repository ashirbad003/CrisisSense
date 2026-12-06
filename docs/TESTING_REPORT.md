# Testing Report
- **Backend Pytest:** 12/12 tests passed (`python -m pytest -v`).
- **Frontend TypeScript:** `tsc --noEmit` passed with 0 errors.
- **Alembic Migrations:** `alembic revision --autogenerate` and `alembic upgrade head` succeeded.
- **Known Environment Blockers:**
  - `F:` is formatted as `FAT32`, which causes Node.js `readlink` `EISDIR` during `next build` page-data collection. Moving to an NTFS drive or building inside Linux Docker resolves this.
  - Docker Desktop daemon is not running on this host.
  - `gcloud` CLI is not installed on this host.
