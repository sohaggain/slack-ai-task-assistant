"""End-to-end test of the /slack/events webhook using FastAPI's TestClient,
with the Anthropic and Asana calls mocked at the network boundary.

This validates the whole chain: signature verification -> event parsing ->
AI extraction -> routing -> adapter call -> Slack confirmation reply.
"""

import hashlib
import hmac
import json
import time
from types import SimpleNamespace

import httpx
import respx
from fastapi.testclient import TestClient

from src import main as main_module

client = TestClient(main_module.app)
SECRET = main_module.settings.slack_signing_secret


def _signed_headers(body: bytes):
    ts = str(int(time.time()))
    basestring = f"v0:{ts}:{body.decode('utf-8')}".encode("utf-8")
    sig = "v0=" + hmac.new(SECRET.encode("utf-8"), basestring, hashlib.sha256).hexdigest()
    return {"X-Slack-Request-Timestamp": ts, "X-Slack-Signature": sig}


def test_url_verification_challenge():
    body = json.dumps({"type": "url_verification", "challenge": "abc123"}).encode()
    response = client.post("/slack/events", data=body, headers=_signed_headers(body))

    assert response.status_code == 200
    assert response.text == "abc123"


def test_invalid_signature_rejected():
    body = json.dumps({"type": "url_verification", "challenge": "abc123"}).encode()
    response = client.post(
        "/slack/events",
        data=body,
        headers={"X-Slack-Request-Timestamp": str(int(time.time())), "X-Slack-Signature": "v0=invalid"},
    )

    assert response.status_code == 401


@respx.mock
def test_message_event_creates_task_and_replies(monkeypatch):
    tool_input = {
        "action": "create_task",
        "title": "Review Q3 pricing document",
        "assignee_name": "Sohag",
        "confidence": 0.9,
    }
    fake_ai_response = SimpleNamespace(content=[SimpleNamespace(type="tool_use", input=tool_input)])
    monkeypatch.setattr(
        main_module._intent_extractor._client.messages, "create", lambda **kwargs: fake_ai_response
    )

    respx.post("https://app.asana.com/api/1.0/tasks").mock(
        return_value=httpx.Response(201, json={"data": {"gid": "task-1", "permalink_url": "https://asana.com/task-1"}})
    )
    slack_reply_route = respx.post("https://slack.com/api/chat.postMessage").mock(
        return_value=httpx.Response(200, json={"ok": True})
    )

    payload = {
        "type": "event_callback",
        "team_id": "T123",
        "event_id": "Ev123",
        "event": {
            "type": "message",
            "channel": "C123",
            "user": "U456",
            "ts": "1699999999.000100",
            "text": "Create a task for Sohag to review this document tomorrow.",
        },
    }
    body = json.dumps(payload).encode()

    response = client.post("/slack/events", data=body, headers=_signed_headers(body))

    assert response.status_code == 200
    assert slack_reply_route.called


def test_duplicate_event_id_ignored():
    payload = {
        "type": "event_callback",
        "team_id": "T123",
        "event_id": "Ev-duplicate",
        "event": {"type": "message", "channel": "C123", "user": "U456", "ts": "1", "text": "hello"},
    }
    body = json.dumps(payload).encode()

    first = client.post("/slack/events", data=body, headers=_signed_headers(body))
    second = client.post("/slack/events", data=body, headers=_signed_headers(body))

    assert first.status_code == 200
    assert second.json().get("duplicate") is True
