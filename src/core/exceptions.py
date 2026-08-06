"""Application-level exception types.

Using specific exception classes (instead of raising generic Exception)
lets the FastAPI layer return correct HTTP status codes and lets calling
code catch failures precisely.
"""


class SlackAIAssistantError(Exception):
    """Base class for all application-specific errors."""


class InvalidSlackSignatureError(SlackAIAssistantError):
    """Raised when a Slack webhook request fails signature verification."""


class UnsupportedIntentError(SlackAIAssistantError):
    """Raised when the AI could not confidently map a message to a supported action."""


class IntegrationNotConfiguredError(SlackAIAssistantError):
    """Raised when the requested PM tool adapter is missing required credentials."""


class ExternalAPIError(SlackAIAssistantError):
    """Raised when a downstream API (Slack, Asana, Jira, ClickUp, Anthropic) fails."""

    def __init__(self, service: str, message: str, status_code: int | None = None):
        self.service = service
        self.status_code = status_code
        super().__init__(f"[{service}] {message}")


class AmbiguousAssigneeError(SlackAIAssistantError):
    """Raised when the mentioned assignee cannot be resolved to a known user."""
