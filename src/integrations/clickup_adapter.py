"""ClickUp integration adapter.

Uses the ClickUp REST API v2 (https://developer.clickup.com/reference/createtask).
"""

from __future__ import annotations

from datetime import datetime, time, timezone

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from src.core.exceptions import ExternalAPIError, IntegrationNotConfiguredError
from src.core.logging_config import get_logger
from src.integrations.base import BasePMAdapter
from src.models.task import TaskRequest, TaskResult

logger = get_logger(__name__)

CLICKUP_API_BASE = "https://api.clickup.com/api/v2"

_PRIORITY_MAP = {"urgent": 1, "high": 2, "medium": 3, "low": 4}


class ClickUpAdapter(BasePMAdapter):
    name = "clickup"

    def __init__(
        self,
        api_token: str,
        default_list_id: str,
        user_map: dict[str, str] | None = None,
        timeout: float = 10.0,
    ):
        self._token = api_token
        self._list_id = default_list_id
        self._user_map = {k.lower(): v for k, v in (user_map or {}).items()}
        self._timeout = timeout

    def is_configured(self) -> bool:
        return bool(self._token and self._list_id)

    def resolve_assignee(self, name: str) -> str | None:
        return self._user_map.get(name.strip().lower().lstrip("@"))

    @retry(reraise=True, stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=6))
    def create_task(self, task: TaskRequest) -> TaskResult:
        if not self.is_configured():
            raise IntegrationNotConfiguredError("ClickUp adapter is missing CLICKUP_API_TOKEN or list ID")

        payload: dict = {
            "name": task.title,
            "description": task.description or f"Created via Slack AI Task Assistant, requested by {task.requested_by}.",
        }
        if task.due_date:
            due_dt = datetime.combine(task.due_date, time(17, 0), tzinfo=timezone.utc)
            payload["due_date"] = int(due_dt.timestamp() * 1000)
            payload["due_date_time"] = True
        if task.priority and task.priority in _PRIORITY_MAP:
            payload["priority"] = _PRIORITY_MAP[task.priority]

        assignee_id = self.resolve_assignee(task.assignee_name) if task.assignee_name else None
        if assignee_id:
            payload["assignees"] = [int(assignee_id)]

        headers = {"Authorization": self._token, "Content-Type": "application/json"}

        with httpx.Client(timeout=self._timeout) as client:
            response = client.post(f"{CLICKUP_API_BASE}/list/{self._list_id}/task", json=payload, headers=headers)

        if response.status_code >= 400:
            logger.error("clickup_create_task_failed", status_code=response.status_code, body=response.text)
            raise ExternalAPIError("clickup", response.text, status_code=response.status_code)

        body = response.json()
        return TaskResult(pm_tool=self.name, task_id=body["id"], url=body.get("url"))
