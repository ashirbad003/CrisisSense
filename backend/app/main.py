from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from app.core.config import get_settings
from app.database.session import engine, Base, SessionLocal
from app.models.models import User, LabelledTestCase
from app.security.auth import hash_password
from app.api.routes import auth, reports, incidents, operations

settings = get_settings()
limiter = Limiter(key_func=get_remote_address, default_limits=[f"{settings.RATE_LIMIT_PER_MINUTE}/minute"])


def seed_defaults():
    db = SessionLocal()
    try:
        if not db.query(User).filter(User.username == "admin").first():
            db.add(
                User(
                    username="admin",
                    email="admin@crisissense.local",
                    hashed_password=hash_password("CrisisAdmin!2026"),
                    role="admin",
                )
            )
        if not db.query(User).filter(User.username == "operator").first():
            db.add(
                User(
                    username="operator",
                    email="operator@crisissense.local",
                    hashed_password=hash_password("Operator!2026"),
                    role="operator",
                )
            )
        if db.query(LabelledTestCase).count() == 0:
            db.add_all([
                LabelledTestCase(
                    message="5 people trapped on roof in Sundarbans, water rising fast, need boat immediately!",
                    expected_language="English",
                    expected_location="Sundarbans",
                    expected_people_count=5,
                    expected_urgency="critical",
                    expected_verification_required=True,
                ),
                LabelledTestCase(
                    message="Paani bhar raha hai ghar mein, 3 log phanse hain, madad bhejo!",
                    expected_language="Romanized Hindi",
                    expected_location=None,
                    expected_people_count=3,
                    expected_urgency="critical",
                    expected_verification_required=True,
                ),
                LabelledTestCase(
                    message="Bonna hoyeche, amar bari te jol dhukche, sahajyo chai",
                    expected_language="Romanized Bengali",
                    expected_location=None,
                    expected_people_count=None,
                    expected_urgency="high",
                    expected_verification_required=True,
                ),
            ])
        db.commit()
    finally:
        db.close()


def provision_production_accounts():
    """Provision initial operator/admin accounts in production from env vars if not already present."""
    if not (
        (settings.BOOTSTRAP_OPERATOR_USERNAME and settings.BOOTSTRAP_OPERATOR_PASSWORD)
        or (settings.BOOTSTRAP_ADMIN_USERNAME and settings.BOOTSTRAP_ADMIN_PASSWORD)
    ):
        return
    db = SessionLocal()
    try:
        for uname, pwd, role in [
            (settings.BOOTSTRAP_ADMIN_USERNAME, settings.BOOTSTRAP_ADMIN_PASSWORD, "admin"),
            (settings.BOOTSTRAP_OPERATOR_USERNAME, settings.BOOTSTRAP_OPERATOR_PASSWORD, "operator"),
        ]:
            uname = uname.strip()
            if uname and pwd and len(pwd) >= 8:
                if not db.query(User).filter(User.username == uname).first():
                    db.add(
                        User(
                            username=uname,
                            email=f"{uname}@crisissense.local",
                            hashed_password=hash_password(pwd),
                            role=role,
                        )
                    )
        db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.APP_ENV == "production" and settings.SECRET_KEY.startswith("dev-only"):
        raise RuntimeError("Insecure SECRET_KEY in production environment")
    Base.metadata.create_all(bind=engine)
    if settings.APP_ENV != "production":
        seed_defaults()
    else:
        provision_production_accounts()
    yield


app = FastAPI(
    title="CrisisSense: AI Emergency Triage Command Center API",
    version="1.0.0",
    description="Turning Emergency Messages into Actionable Intelligence.",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth.router)
app.include_router(reports.router)
app.include_router(incidents.router)
app.include_router(operations.router)
