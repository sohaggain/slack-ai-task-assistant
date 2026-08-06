"""Adapter interface that every project-management integration must
implement. This is the classic Adapter/Strategy pattern: `router.py`
depends only on this abstraction, so adding a 4th tool (e.g. Trello, Monday)
never requires changing routing or AI logic.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from src.models.task import TaskRequest, TaskResult


class BasePMAdapter(ABC):
    """Common interface for all project-management tool adapters."""

    name: str

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if the adapter has the credentials it needs to run."""

    @abstractmethod
    def create_task(self, task: TaskRequest) -> TaskResult:
        """Create a task in the downstream system and return its identifier/URL."""

    @abstractmethod
    def resolve_assignee(self, name: str) -> str | None:
        """Resolve a human-readable name to a system-specific user identifier.

        Returns None (rather than raising) when the assignee cannot be
        confidently resolved, so callers can decide how to degrade
        gracefully (e.g. create the task unassigned + notify in Slack).
        """
