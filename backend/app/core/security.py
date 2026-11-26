from __future__ import annotations

import base64
import hashlib
import hmac
import os
import re
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import Settings

# Sri Lankan mobile operator prefixes: 70, 71, 72, 74, 75, 76, 77, 78
_SL_MOBILE_REGEX = re.compile(r"^(?:\+?94|0)?(7[01245678]\d{7})$")


def normalize_sri_lanka_phone(raw_phone: str) -> str:
    """Validate and normalize a Sri Lankan mobile number to canonical E.164 (+947XXXXXXXX)."""
    compact = re.sub(r"[\s\-()]+", "", raw_phone.strip())
    match = _SL_MOBILE_REGEX.match(compact)
    if not match:
        raise ValueError(
            "Invalid Sri Lankan mobile number. Expected format: +947XXXXXXXX or 07XXXXXXXX."
        )
    return f"+94{match.group(1)}"


def mask_phone(phone_e164: str | None) -> str | None:
    if not phone_e164 or len(phone_e164) < 12:
        return None
    return f"{phone_e164[:5]} *** **{phone_e164[-2:]}"


def _derive_aes256_key(secret: str) -> bytes:
    return hashlib.sha256(f"dengue-watch:aes256:{secret}".encode()).digest()


def encrypt_pii(plaintext: str, *, settings: Settings) -> str:
    """Encrypt sensitive PII using AES-256-GCM with a fresh 96-bit nonce."""
    key = _derive_aes256_key(settings.pii_encryption_key)
    nonce = os.urandom(12)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext.encode("utf-8"), None)
    return base64.urlsafe_b64encode(nonce + ciphertext).decode("ascii")


def decrypt_pii(token: str, *, settings: Settings) -> str:
    """Decrypt AES-256-GCM encrypted PII."""
    raw = base64.urlsafe_b64decode(token.encode("ascii"))
    nonce, ciphertext = raw[:12], raw[12:]
    key = _derive_aes256_key(settings.pii_encryption_key)
    return AESGCM(key).decrypt(nonce, ciphertext, None).decode("utf-8")


def compute_blind_index(canonical_phone: str, *, settings: Settings) -> str:
    """Deterministic keyed HMAC-SHA256 blind index for unique phone lookup without plaintext."""
    return hmac.new(
        settings.phone_blind_index_pepper.encode("utf-8"),
        canonical_phone.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def hash_ip(ip_address: str | None, *, settings: Settings) -> str | None:
    if not ip_address:
        return None
    return hmac.new(
        settings.phone_blind_index_pepper.encode("utf-8"),
        f"ip:{ip_address}".encode(),
        hashlib.sha256,
    ).hexdigest()


def generate_otp_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_otp(otp_code: str, salt: str) -> str:
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        otp_code.encode("utf-8"),
        salt.encode("utf-8"),
        100_000,
    )
    return derived.hex()


def verify_otp_hash(otp_code: str, salt: str, expected_hash: str) -> bool:
    computed = hash_otp(otp_code, salt)
    return hmac.compare_digest(computed, expected_hash)


def generate_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_refresh_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def create_access_token(
    *,
    user_id: str,
    role: str,
    assigned_gn_codes: list[str],
    assigned_moh_code: str | None,
    settings: Settings,
) -> tuple[str, int]:
    expires_seconds = settings.jwt_access_token_expire_minutes * 60
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": user_id,
        "role": role,
        "gns": sorted(assigned_gn_codes),
        "moh": assigned_moh_code,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=expires_seconds)).timestamp()),
        "typ": "access",
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, expires_seconds


def decode_access_token(token: str, *, settings: Settings) -> dict[str, Any]:
    decoded = jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
        options={"require": ["sub", "role", "exp", "typ"]},
    )
    if decoded.get("typ") != "access":
        raise jwt.InvalidTokenError("Invalid token type")
    return dict(decoded)
