from __future__ import annotations

import hmac
from hashlib import sha256

from utils.security import validate_webhook_signature


def test_validate_webhook_signature_accepts_valid_digest() -> None:
    body = b'{"test":true}'
    secret = "my-secret"
    signature = hmac.new(secret.encode(), body, sha256).hexdigest()

    assert validate_webhook_signature(body=body, secret=secret, provided_signature=signature)


def test_validate_webhook_signature_rejects_invalid_digest() -> None:
    assert not validate_webhook_signature(body=b"{}", secret="secret", provided_signature="bad")
