import hashlib
import hmac
import time

import pytest

from src.core.exceptions import InvalidSlackSignatureError
from src.slack.verify import verify_slack_signature

SECRET = "test-signing-secret"


def _sign(body: bytes, timestamp: str, secret: str = SECRET) -> str:
    basestring = f"v0:{timestamp}:{body.decode('utf-8')}".encode("utf-8")
    return "v0=" + hmac.new(secret.encode("utf-8"), basestring, hashlib.sha256).hexdigest()


def test_valid_signature_passes():
    body = b'{"type":"event_callback"}'
    ts = str(int(time.time()))
    sig = _sign(body, ts)

    # Should not raise
    verify_slack_signature(SECRET, body, ts, sig)


def test_missing_headers_rejected():
    with pytest.raises(InvalidSlackSignatureError):
        verify_slack_signature(SECRET, b"{}", None, None)


def test_stale_timestamp_rejected():
    body = b"{}"
    old_ts = str(int(time.time()) - 10_000)
    sig = _sign(body, old_ts)

    with pytest.raises(InvalidSlackSignatureError):
        verify_slack_signature(SECRET, body, old_ts, sig, tolerance_seconds=300)


def test_tampered_body_rejected():
    body = b'{"type":"event_callback"}'
    ts = str(int(time.time()))
    sig = _sign(body, ts)

    tampered_body = b'{"type":"event_callback","extra":"injected"}'

    with pytest.raises(InvalidSlackSignatureError):
        verify_slack_signature(SECRET, tampered_body, ts, sig)


def test_missing_secret_rejected():
    body = b"{}"
    ts = str(int(time.time()))
    sig = _sign(body, ts)

    with pytest.raises(InvalidSlackSignatureError):
        verify_slack_signature("", body, ts, sig)
