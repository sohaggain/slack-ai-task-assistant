"""Jira Cloud integration adapter.

Uses the Jira REST API v3 (https://developer.atlassian.com/cloud/jira/platform/rest/v3/)
with Basic Auth (email + API token), which is Atlassian's standard method
for server-to-server integrations against Jira Cloud.
"""

from __future__ import annotations

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from src.core.exceptions import ExternalAPIError, IntegrationNotConfiguredError
from src.core.logging_config import get_logger
from src.integrations.base import BasePMAdapter
from src.models.task import TaskRequest, TaskResult

logger = get_logger(__name__)

_PRIORITY_MAP = {"low": "Low", "medium": "Medium", "high": "High", "urgent": "Highest"}


class JiraAdapter(BasePMAdapter):
    name = "jira"

    def __init__(
        self,
        base_url: str,
        email: str,
        api_token: str,
        default_project_key: str,
        user_map: dict[str, str] | None = None,
        timeout: float = 10.0,
    ):
        self._base_url = base_url.rstrip("/")
        self._email = email
        self._api_token = api_token
        self._project_key = default_project_key
        self._user_map = {k.lower(): v for k, v in (user_map or {}).items()}
        self._timeout = timeout

    def is_configured(self) -> bool:
        return bool(self._base_url and self._email and self._api_token and self._project_key)

    def resolve_assignee(self, name: str) -> str | None:
        return self._user_map.get(name.strip().lower().lstrip("@"))

    @retry(reraise=True, stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=6))
    def create_task(self, task: TaskRequest) -> TaskResult:
        if not self.is_configured():
            raise IntegrationNotConfiguredError("Jira adapter is missing base URL, email, token, or project key")

        fields: dict = {
            "project": {"key": self._project_key},
            "summary": task.title,
            "description": {
                "type": "doc",
                "version": 1,
                "content": [
                    {
                        "type": "paragraph",
                        "content": [{"type": "text", "text": task.description or "Created via Slack AI Task Assistant."}],
                    }
                ],
            },
            "issuetype": {"name": "Task"},
        }
        if task.due_date:
            fields["duedate"] = task.due_date.isoformat()
        if task.priority and task.priority in _PRIORITY_MAP:
            fields["priority"] = {"name": _PRIORITY_MAP[task.priority]}

        account_id = self.resolve_assignee(task.assignee_name) if task.assignee_name else None
        if account_id:
            fields["assignee"] = {"accountId": account_id}

        with httpx.Client(timeout=self._timeout, auth=(self._email, self._api_token)) as client:
            response = client.post(f"{self._base_url}/rest/api/3/issue", json={"fields": fields})

        if response.status_code >= 400:
            logger.error("jira_create_task_failed", status_code=response.status_code, body=response.text)
            raise ExternalAPIError("jira", response.text, status_code=response.status_code)

        body = response.json()
        key = body["key"]
        url = f"{self._base_url}/browse/{key}"
        return TaskResult(pm_tool=self.name, task_id=key, url=url)
