# Security Architecture
- **Authentication & RBAC:** JWT (`HS256`) + `bcrypt` password hashing + `require_role(["admin", "operator"])`.
- **Production Guard:** `main.py` refuses to start in `APP_ENV=production` with the default `SECRET_KEY` and skips dev user seeding.
- **Input/Output:** PII masking (`[MASKED_PHONE]`, `[MASKED_EMAIL]`, `[MASKED_ID]`), HTML escaping, prompt injection detection, and `slowapi` rate limiting.
