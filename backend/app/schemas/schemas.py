from datetime import datetime
from typing import List, Literal, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator, ConfigDict


UrgencyLevel = Literal["critical", "high", "medium", "low", "unknown"]


class LocationSchema(BaseModel):
    raw_text: Optional[str] = None
    normalized_name: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class InjurySchema(BaseModel):
    reported: Optional[bool] = None
    count: Optional[int] = Field(default=None, ge=0)
    details: Optional[str] = None


class ExtractedReportSchema(BaseModel):
    report_id: str
    original_message: str
    language: str = "unknown"
    location: LocationSchema = Field(default_factory=LocationSchema)
    people_count: Optional[int] = Field(default=None, ge=0)
    injuries: InjurySchema = Field(default_factory=InjurySchema)
    resources_needed: List[str] = Field(default_factory=list)
    urgency: UrgencyLevel = "unknown"
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    reason: str = ""
    verification_required: bool = True

    @field_validator("confidence")
    @classmethod
    def clamp_confidence(cls, v: float) -> float:
        return round(max(0.0, min(1.0, float(v))), 4)


class ReportInput(BaseModel):
    message: str = Field(..., min_length=1, max_length=5000)
    source_channel: str = Field(default="web", max_length=64)


class BulkReportInput(BaseModel):
    messages: List[ReportInput] = Field(..., min_length=1, max_length=100)


class IncidentEditRequest(BaseModel):
    category: Optional[str] = None
    priority: Optional[UrgencyLevel] = None
    location_raw: Optional[str] = None
    location_normalized: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    location_verified: Optional[bool] = None
    people_count: Optional[int] = Field(default=None, ge=0)
    injuries_reported: Optional[bool] = None
    injuries_count: Optional[int] = Field(default=None, ge=0)
    injuries_details: Optional[str] = None
    resources_needed: Optional[List[str]] = None
    reason: Optional[str] = None


class IncidentRejectRequest(BaseModel):
    reason: str = Field(..., min_length=3, max_length=1000)


class IncidentConfirmRequest(BaseModel):
    notes: Optional[str] = Field(default=None, max_length=1000)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    username: str


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=255)
    password: str = Field(..., min_length=4, max_length=128)


class PublicRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    username: str = Field(..., min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_email_format(cls, v: str) -> str:
        val = v.strip().lower()
        if "@" not in val or "." not in val.split("@")[-1]:
            raise ValueError("Invalid email address format")
        return val

    @field_validator("password")
    @classmethod
    def validate_password_policy(cls, v: str) -> str:
        if not any(c.isalpha() for c in v) or not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one letter and one number")
        return v


class UserCreateRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)
    role: Literal["admin", "operator", "viewer"] = "operator"


class IncidentOut(BaseModel):
    id: str
    category: str
    priority: str
    status: str
    verification_required: bool
    confidence: float
    reason: str
    people_count: Optional[int]
    injuries_reported: Optional[bool]
    injuries_count: Optional[int]
    injuries_details: Optional[str]
    resources_needed: List[str]
    location_raw: Optional[str]
    location_normalized: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    location_verified: bool
    ai_unavailable: bool
    created_at: datetime
    updated_at: datetime
    original_message: Optional[str] = None
    masked_message: Optional[str] = None
    language: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
