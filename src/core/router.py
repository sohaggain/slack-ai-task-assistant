"""Routing layer: takes a validated `CreateTaskIntent` + Slack context and
dispatches it to the correct PM adapter (Asana / Jira / ClickUp).

This is intentionally the *only* place that decides "which adapter runs" —
neither the AI layer nor the adapters themselves make that decision, which
keeps the system auditable and easy to extend.
"""

from __future__ import annotations

from src.ai.schemas import CreateTaskIntent
from src.core.exceptions import IntegrationNotConfiguredError
from src.core.logging_config import get_logger
from src.integrations.base import BasePMAdapter
from src.models.task import TaskRequest, TaskResult

logger = get_logger(__name__)


class TaskRouter:
    """Selects a PM adapter based on the extracted intent and executes the
    task-creation request."""

    def __init__(self, adapters: dict[str, BasePMAdapter], default_tool: str):
        self._adapters = adapters
        self._default_tool = default_tool

    def route(
        self,
        intent: CreateTaskIntent,
        *,
        source_channel: str,
        source_thread_ts: str | None,
        requested_by: str,
    ) -> TaskResult:
        tool_name = intent.pm_tool or self._default_tool
        adapter = self._adapters.get(tool_name)

        if adapter is None or not adapter.is_configured():
            logger.warning("pm_adapter_unavailable", requested_tool=tool_name)
            raise IntegrationNotConfiguredError(
                f"'{tool_name}' is not available or not fully configured on this deployment."
            )

        task = TaskRequest(
            title=intent.title,
            description=intent.description,
            assignee_name=intent.assignee_name,
            due_date=intent.due_date,
            priority=intent.priority,
            source_channel=source_channel,
            source_thread_ts=source_thread_ts,
            requested_by=requested_by,
        )

        logger.info("routing_task", pm_tool=tool_name, requested_by=requested_by)
        result = adapter.create_task(task)
        logger.info("task_created", pm_tool=tool_name, task_id=result.task_id)
        return result
