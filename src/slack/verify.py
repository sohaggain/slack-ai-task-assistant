"""Slack request signature verification.

Implements Slack's official signing-secret verification scheme:
https://api.slack.com/authentication/verifying-requests-from-slack

This is a mandatory security control: without it, anyone who discovers the
webhook URL could forge requests and trigger task creation as if it came
from a real Slack workspace.
"""

from __future__ import annotations

import hashlib
import hmac
import time

from src.core.exceptions import InvalidSlackSignatureError


def verify_slack_signature(
    signing_secret: str,
    request_body: bytes,
    timestamp_header: str | None,
    signature_header: str | None,
    tolerance_seconds: int = 300,
) -> None:
    """Verify that a webhook request genuinely originated from Slack.

    Raises:
        InvalidSlackSignatureError: if headers are missing, the timestamp is
            stale (replay-attack protection), or the computed signature does
            not match.
    """
    if not signing_secret:
        raise InvalidSlackSignatureError("SLACK_SIGNING_SECRET is not configured on the server")

    if not timestamp_header or not signature_header:
        raise InvalidSlackSignatureError("Missing Slack signature headers")

    try:
        request_ts = int(timestamp_header)
    except ValueError as exc:
        raise InvalidSlackSignatureError("Invalid X-Slack-Request-Timestamp header") from exc

    if abs(time.time() - request_ts) > tolerance_seconds:
        raise InvalidSlackSignatureError("Slack request timestamp outside allowed tolerance (possible replay)")

    basestring = f"v0:{timestamp_header}:{request_body.decode('utf-8')}".encode("utf-8")
    computed_signature = "v0=" + hmac.new(
        signing_secret.encode("utf-8"), basestring, hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(computed_signature, signature_header):
        raise InvalidSlackSignatureError("Signature mismatch")
