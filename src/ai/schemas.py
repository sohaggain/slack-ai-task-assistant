"""Pydantic schemas that define the structured output contract between the
LLM and the rest of the application.

The AI never freely generates text that gets executed. It must return data
that matches `CreateTaskIntent` (or another supported intent), which is then
validated by Pydantic before any external API call is made. This is the
main guardrail against prompt injection / hallucinated actions.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class CreateTaskIntent(BaseModel):
    """Structured representation of a 'create a task' request extracted from
    a Slack message."""

    action: Literal["create_task"] = "create_task"
    title: str = Field(..., min_length=3, max_length=200, description="Short, clear task title")
    description: str | None = Field(default=None, max_length=2000)
    assignee_name: str | None = Field(
        default=None, description="Name/handle of the person the task should be assigned to"
    )
    due_date: date | None = Field(default=None, description="Resolved absolute due date, ISO 8601")
    priority: Literal["low", "medium", "high", "urgent"] | None = Field(default=None)
    pm_tool: Literal["asana", "jira", "clickup"] | None = Field(
        default=None, description="Explicitly requested PM tool, if the user named one"
    )


class UnsupportedIntent(BaseModel):
    """Returned by the AI when the message is not an actionable task request
    (e.g. small talk, a question, or missing required information)."""

    action: Literal["unsupported"] = "unsupported"
    reason: str = Field(..., description="Short human-readable explanation")
    clarification_needed: str | None = Field(
        default=None, description="A follow-up question to ask the user, if applicable"
    )


class ExtractedIntent(BaseModel):
    """Top-level wrapper returned by the intent extractor."""

    intent: CreateTaskIntent | UnsupportedIntent
    confidence: float = Field(..., ge=0.0, le=1.0)
