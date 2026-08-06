"""Asana integration adapter.

Uses the Asana REST API (https://developers.asana.com/reference/createtask)
with a Personal Access Token or a service-account token. In production,
prefer a dedicated Asana "service" user + OAuth token over a personal token.
"""

from __future__ import annotations

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from src.core.exceptions import ExternalAPIError, IntegrationNotConfiguredError
from src.core.logging_config import get_logger
from src.integrations.base import BasePMAdapter
from src.models.task import TaskRequest, TaskResult

logger = get_logger(__name__)

ASANA_API_BASE = "https://app.asana.com/api/1.0"


class AsanaAdapter(BasePMAdapter):
    name = "asana"

    def __init__(
        self,
        access_token: str,
        default_project_gid: str,
        default_workspace_gid: str,
        user_map: dict[str, str] | None = None,
        timeout: float = 10.0,
    ):
        self._token = access_token
        self._project_gid = default_project_gid
        self._workspace_gid = default_workspace_gid
        self._user_map = {k.lower(): v for k, v in (user_map or {}).items()}
        self._timeout = timeout

    def is_configured(self) -> bool:
        return bool(self._token and self._project_gid)

    def resolve_assignee(self, name: str) -> str | None:
        return self._user_map.get(name.strip().lower().lstrip("@"))

    @retry(reraise=True, stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=6))
    def create_task(self, task: TaskRequest) -> TaskResult:
        if not self.is_configured():
            raise IntegrationNotConfiguredError("Asana adapter is missing ASANA_ACCESS_TOKEN or project GID")

        data: dict = {
            "name": task.title,
            "notes": self._build_notes(task),
            "projects": [self._project_gid],
        }
        if task.due_date:
            data["due_on"] = task.due_date.isoformat()

        assignee_gid = self.resolve_assignee(task.assignee_name) if task.assignee_name else None
        if assignee_gid:
            data["assignee"] = assignee_gid

        headers = {"Authorization": f"Bearer {self._token}"}

        with httpx.Client(timeout=self._timeout) as client:
            response = client.post(f"{ASANA_API_BASE}/tasks", json={"data": data}, headers=headers)

        if response.status_code >= 400:
            logger.error("asana_create_task_failed", status_code=response.status_code, body=response.text)
            raise ExternalAPIError("asana", response.text, status_code=response.status_code)

        body = response.json()["data"]
        return TaskResult(pm_tool=self.name, task_id=body["gid"], url=body.get("permalink_url"))

    @staticmethod
    def _build_notes(task: TaskRequest) -> str:
        lines = []
        if task.description:
            lines.append(task.description)
        lines.append(f"\nCreated via Slack AI Task Assistant, requested by {task.requested_by}.")
        if task.priority:
            lines.append(f"Priority: {task.priority}")
        return "\n".join(lines)
