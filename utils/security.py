from __future__ import annotations

import hmac
from hashlib import sha256


def _build_signed_payload(body: bytes, timestamp: str | None) -> bytes:
    if not timestamp:
        return body
    return f"{timestamp}.".encode("utf-8") + body


def validate_webhook_signature(
    *,
    body: bytes,
    secret: str,
    provided_signature: str | None,
    timestamp: str | None = None,
) -> bool:
    if not provided_signature:
        return False

    normalized = provided_signature.strip()
    if normalized.startswith("sha256="):
        normalized = normalized.split("=", 1)[1]

    expected = hmac.new(
        secret.encode("utf-8"),
        _build_signed_payload(body, timestamp),
        sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, normalized)
