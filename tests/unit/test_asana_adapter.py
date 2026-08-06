import datetime as dt

import httpx
import pytest
import respx

from src.core.exceptions import ExternalAPIError, IntegrationNotConfiguredError
from src.integrations.asana_adapter import AsanaAdapter
from src.models.task import TaskRequest


def _task_request(**overrides):
    defaults = dict(
        title="Review Q3 pricing document",
        description=None,
        assignee_name="Sohag",
        due_date=dt.date(2026, 8, 10),
        priority="high",
        source_channel="C123",
        source_thread_ts="1699999999.000100",
        requested_by="U456",
    )
    defaults.update(overrides)
    return TaskRequest(**defaults)


@respx.mock
def test_create_task_success():
    adapter = AsanaAdapter(
        access_token="token",
        default_project_gid="proj-1",
        default_workspace_gid="ws-1",
        user_map={"sohag": "user-gid-1"},
    )
    route = respx.post("https://app.asana.com/api/1.0/tasks").mock(
        return_value=httpx.Response(
            201, json={"data": {"gid": "task-999", "permalink_url": "https://app.asana.com/0/proj-1/task-999"}}
        )
    )

    result = adapter.create_task(_task_request())

    assert route.called
    sent_body = route.calls.last.request.content
    assert result.pm_tool == "asana"
    assert result.task_id == "task-999"
    assert result.url.endswith("task-999")
    assert b"user-gid-1" in sent_body  # resolved assignee was included


@respx.mock
def test_create_task_api_error_raises():
    adapter = AsanaAdapter(access_token="token", default_project_gid="proj-1", default_workspace_gid="ws-1")
    respx.post("https://app.asana.com/api/1.0/tasks").mock(return_value=httpx.Response(400, text="bad request"))

    with pytest.raises(ExternalAPIError):
        adapter.create_task(_task_request())


def test_not_configured_raises():
    adapter = AsanaAdapter(access_token="", default_project_gid="", default_workspace_gid="")

    with pytest.raises(IntegrationNotConfiguredError):
        adapter.create_task(_task_request())


def test_resolve_assignee_unknown_returns_none():
    adapter = AsanaAdapter(access_token="token", default_project_gid="proj-1", default_workspace_gid="ws-1")
    assert adapter.resolve_assignee("unknown-person") is None
