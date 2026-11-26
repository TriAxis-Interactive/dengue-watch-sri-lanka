from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Protocol

from app.schemas.geography import SupportedLocale


@dataclass(frozen=True, slots=True)
class SentOtpRecord:
    phone_e164: str
    otp_code: str
    locale: SupportedLocale


class SmsProvider(Protocol):
    async def send_otp(
        self, *, phone_e164: str, otp_code: str, locale: SupportedLocale
    ) -> None: ...


class SandboxSmsProvider:
    """In-memory sandbox SMS adapter for local development and automated tests.

    Never writes raw phone numbers or OTP codes to stdout/logs.
    """

    def __init__(self) -> None:
        self._outbox: deque[SentOtpRecord] = deque(maxlen=100)

    async def send_otp(
        self, *, phone_e164: str, otp_code: str, locale: SupportedLocale
    ) -> None:
        self._outbox.append(
            SentOtpRecord(phone_e164=phone_e164, otp_code=otp_code, locale=locale)
        )

    def latest_otp_for(self, phone_e164: str) -> str | None:
        for record in reversed(self._outbox):
            if record.phone_e164 == phone_e164:
                return record.otp_code
        return None

    def clear(self) -> None:
        self._outbox.clear()
