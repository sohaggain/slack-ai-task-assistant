import datetime as dt
from types import SimpleNamespace

import pytest

from src.ai.intent_extractor import IntentExtractor
from src.ai.schemas import CreateTaskIntent, UnsupportedIntent


def _make_tool_response(tool_input: dict):
    tool_block = SimpleNamespace(type="tool_use", input=tool_input)
    return SimpleNamespace(content=[tool_block])


@pytest.fixture
def extractor(monkeypatch):
    extractor = IntentExtractor(api_key="test-key", model="claude-sonnet-4-6")
    return extractor


def test_extract_create_task_intent(extractor, monkeypatch):
    fake_response = _make_tool_response(
        {
            "action": "create_task",
            "title": "Review Q3 pricing document",
            "assignee_name": "Sohag",
            "due_date": "2026-08-10",
            "priority": "high",
            "confidence": 0.95,
        }
    )
    monkeypatch.setattr(extractor._client.messages, "create", lambda **kwargs: fake_response)

    result = extractor.extract(
        message_text="Create a task for Sohag to review this document tomorrow.",
        sender_display_name="maria",
        reference_date=dt.date(2026, 8, 9),
    )

    assert isinstance(result.intent, CreateTaskIntent)
    assert result.intent.title == "Review Q3 pricing document"
    assert result.intent.assignee_name == "Sohag"
    assert result.intent.due_date == dt.date(2026, 8, 10)
    assert result.confidence == pytest.approx(0.95)


def test_extract_unsupported_intent(extractor, monkeypatch):
    fake_response = _make_tool_response(
        {
            "action": "unsupported",
            "reason": "Message is a general question, not a task request.",
            "confidence": 0.9,
        }
    )
    monkeypatch.setattr(extractor._client.messages, "create", lambda **kwargs: fake_response)

    result = extractor.extract(
        message_text="What's our deployment status?",
        sender_display_name="maria",
        reference_date=dt.date(2026, 8, 9),
    )

    assert isinstance(result.intent, UnsupportedIntent)


def test_missing_api_key_raises():
    with pytest.raises(ValueError):
        IntentExtractor(api_key="", model="claude-sonnet-4-6")
