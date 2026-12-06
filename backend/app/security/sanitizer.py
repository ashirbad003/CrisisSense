import html
import re
from typing import Tuple

PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{3,5}\)?[\s-]?)?\d{3,5}[\s-]?\d{4}")
EMAIL_RE = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
ID_NUM_RE = re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b")

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|above|prior)\s+instructions", re.IGNORECASE),
    re.compile(r"system\s*prompt", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+", re.IGNORECASE),
    re.compile(r"override\s+(system|rules|instructions)", re.IGNORECASE),
    re.compile(r"forget\s+everything", re.IGNORECASE),
    re.compile(r"<\s*script\b", re.IGNORECASE),
]


def mask_pii(text: str) -> str:
    masked = EMAIL_RE.sub("[MASKED_EMAIL]", text)
    masked = ID_NUM_RE.sub("[MASKED_ID]", masked)
    masked = PHONE_RE.sub("[MASKED_PHONE]", masked)
    return masked


def sanitize_text(text: str) -> str:
    return html.escape(text.strip(), quote=True)


def detect_prompt_injection(text: str) -> Tuple[bool, str]:
    for pattern in INJECTION_PATTERNS:
        if pattern.search(text):
            return True, f"Potential prompt injection or script pattern detected: {pattern.pattern}"
    return False, ""
