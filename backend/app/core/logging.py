from __future__ import annotations

import json
import logging
import re
from datetime import UTC, datetime
from typing import Any

# Patterns scrubbed from every structured log entry to enforce PDPA PII safety.
_PII_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    # Sri Lankan mobile numbers: +947XXXXXXXX, 947XXXXXXXX, 07XXXXXXXX
    (re.compile(r"(?<!\d)(?:\+?94|0)?7[0-9]{8}(?!\d)"), "[REDACTED_PHONE]"),
    # Bearer tokens / JWTs
    (
        re.compile(r"(?i)\bBearer\s+[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\b"),
        "Bearer [REDACTED_JWT]",
    ),
    (
        re.compile(r"\beyJ[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\b"),
        "[REDACTED_JWT]",
    ),
    # S3 / CloudFront presigned URL signatures & tokens
    (
        re.compile(r"(?i)(X-Amz-Signature|X-Amz-Credential|X-Amz-Security-Token|Signature)=[^&\s]+"),
        r"\1=[REDACTED_SIG]",
    ),
    # Explicit OTP log fields (otp=123456 or "otp": "123456")
    (
        re.compile(r'(?i)(["\']?otp(?:_code)?["\']?\s*[:=]\s*["\']?)\d{4,8}(["\']?)'),
        r"\1[REDACTED_OTP]\2",
    ),
)


def scrub_pii(text: str) -> str:
    scrubbed = text
    for pattern, replacement in _PII_PATTERNS:
        scrubbed = pattern.sub(replacement, scrubbed)
    return scrubbed


class JsonPiiScrubbingFormatter(logging.Formatter):
    """Formats logs as single-line JSON with mandatory PII scrubbing."""

    def format(self, record: logging.LogRecord) -> str:
        message = scrub_pii(record.getMessage())
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": message,
        }
        request_id = getattr(record, "request_id", None)
        if request_id:
            payload["request_id"] = str(request_id)
        if record.exc_info:
            payload["exception"] = scrub_pii(self.formatException(record.exc_info))
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(level: str = "INFO") -> None:
    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    handler = logging.StreamHandler()
    handler.setFormatter(JsonPiiScrubbingFormatter())

    root_logger.handlers.clear()
    root_logger.addHandler(handler)
