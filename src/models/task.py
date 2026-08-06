"""Internal, tool-agnostic representation of a task, plus the result returned
after a task is created in a downstream PM system.
"""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel


class TaskRequest(BaseModel):
    title: str
    description: str | None = None
    assignee_name: str | None = None
    due_date: date | None = None
    priority: str | None = None
    source_channel: str
    source_thread_ts: str | None = None
    requested_by: str


class TaskResult(BaseModel):
    pm_tool: str
    task_id: str
    url: str | None = None
