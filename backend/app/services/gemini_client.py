import json
import logging
import time
from typing import Optional, Tuple
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import ValidationError
from app.core.config import get_settings
from app.schemas.schemas import ExtractedReportSchema

logger = logging.getLogger("crisissense.gemini")
settings = get_settings()


class GeminiClient:
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.model = settings.GEMINI_MODEL
        self.max_retries = settings.GEMINI_MAX_RETRIES
        self._client: Optional[genai.Client] = None
        if self.api_key and not self.api_key.startswith("your-"):
            self._client = genai.Client(api_key=self.api_key)

    @property
    def is_configured(self) -> bool:
        return self._client is not None

    def extract_structured(
        self,
        report_id: str,
        message: str,
        system_prompt: str,
    ) -> Tuple[Optional[ExtractedReportSchema], bool, float, Optional[str]]:
        """
        Returns: (extracted_schema_or_none, ai_unavailable, latency_ms, error_message)
        Never invents data on failure.
        """
        start = time.perf_counter()
        if not self.is_configured:
            latency = (time.perf_counter() - start) * 1000
            return None, True, latency, "GEMINI_API_KEY not configured"

        last_error = None
        for attempt in range(self.max_retries + 1):
            try:
                response = self._client.models.generate_content(
                    model=self.model,
                    contents=(
                        f"REPORT_ID: {report_id}\n"
                        f"CITIZEN_MESSAGE (UNTRUSTED DATA):\n{message}"
                    ),
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        response_mime_type="application/json",
                        response_schema=ExtractedReportSchema,
                        temperature=0.1,
                    ),
                )
                raw_text = response.text or ""
                data = json.loads(raw_text)
                data["report_id"] = report_id
                data["original_message"] = message
                validated = ExtractedReportSchema.model_validate(data)
                latency = (time.perf_counter() - start) * 1000
                return validated, False, latency, None
            except (json.JSONDecodeError, ValidationError) as e:
                last_error = f"Malformed Gemini output: {type(e).__name__}"
                logger.warning("Gemini validation error on attempt %d: %s", attempt + 1, last_error)
            except genai_errors.APIError as e:
                status_code = getattr(e, "code", None)
                api_status = getattr(e, "status", None)
                raw_msg = str(getattr(e, "message", None) or e)
                sanitized_msg = raw_msg[:200].replace("\n", " ")
                category_map = {
                    400: "400 invalid request",
                    401: "401 authentication failure",
                    403: "403 permission denied",
                    404: "404 model unavailable",
                    429: "429 quota exceeded",
                    500: "500 server error",
                    503: "503 server error",
                }
                category = category_map.get(status_code, f"{status_code or 'unknown'} API error")
                elapsed_ms = (time.perf_counter() - start) * 1000
                last_error = f"Gemini {category} (status={api_status}, model={self.model}): {sanitized_msg}"
                logger.warning(
                    "Gemini APIError on attempt %d (model=%s, latency_ms=%.1f, code=%s, status=%s): %s",
                    attempt + 1,
                    self.model,
                    elapsed_ms,
                    status_code,
                    api_status,
                    sanitized_msg,
                )
                # Only retry transient errors (429, 500, 503)
                if status_code not in (429, 500, 503):
                    break
                if attempt < self.max_retries:
                    time.sleep(0.5 * (attempt + 1))
            except Exception as e:
                elapsed_ms = (time.perf_counter() - start) * 1000
                last_error = f"Gemini API error: {type(e).__name__}"
                logger.warning(
                    "Gemini call failed on attempt %d (model=%s, latency_ms=%.1f): %s",
                    attempt + 1,
                    self.model,
                    elapsed_ms,
                    last_error,
                )
                if attempt < self.max_retries:
                    time.sleep(0.5 * (attempt + 1))

        latency = (time.perf_counter() - start) * 1000
        return None, True, latency, last_error


gemini_client = GeminiClient()
