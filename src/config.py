"""
Centralized application configuration.

All configuration is loaded from environment variables (via a `.env` file in
local development, or real environment variables in production/containers).
No secret ever has a hardcoded default value.
"""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly-typed application settings, populated from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- App ---
    app_env: Literal["development", "staging", "production"] = Field(default="development", alias="APP_ENV")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    port: int = Field(default=8000, alias="PORT")

    # --- Slack ---
    slack_signing_secret: str = Field(default="", alias="SLACK_SIGNING_SECRET")
    slack_bot_token: str = Field(default="", alias="SLACK_BOT_TOKEN")
    slack_allowed_team_id: str = Field(default="", alias="SLACK_ALLOWED_TEAM_ID")
    slack_request_timestamp_tolerance: int = Field(default=300, alias="SLACK_REQUEST_TIMESTAMP_TOLERANCE")

    # --- AI ---
    anthropic_api_key: str = Field(default="", alias="ANTHROPIC_API_KEY")
    ai_model: str = Field(default="claude-sonnet-4-6", alias="AI_MODEL")

    # --- PM tool routing ---
    default_pm_tool: Literal["asana", "jira", "clickup"] = Field(default="asana", alias="DEFAULT_PM_TOOL")

    # --- Asana ---
    asana_access_token: str = Field(default="", alias="ASANA_ACCESS_TOKEN")
    asana_default_workspace_gid: str = Field(default="", alias="ASANA_DEFAULT_WORKSPACE_GID")
    asana_default_project_gid: str = Field(default="", alias="ASANA_DEFAULT_PROJECT_GID")
    asana_user_map_raw: str = Field(default="{}", alias="ASANA_USER_MAP")

    # --- Jira ---
    jira_base_url: str = Field(default="", alias="JIRA_BASE_URL")
    jira_email: str = Field(default="", alias="JIRA_EMAIL")
    jira_api_token: str = Field(default="", alias="JIRA_API_TOKEN")
    jira_default_project_key: str = Field(default="", alias="JIRA_DEFAULT_PROJECT_KEY")

    # --- ClickUp ---
    clickup_api_token: str = Field(default="", alias="CLICKUP_API_TOKEN")
    clickup_default_list_id: str = Field(default="", alias="CLICKUP_DEFAULT_LIST_ID")

    # --- Reliability ---
    http_timeout_seconds: float = Field(default=10.0, alias="HTTP_TIMEOUT_SECONDS")
    http_max_retries: int = Field(default=3, alias="HTTP_MAX_RETRIES")

    @field_validator("asana_user_map_raw")
    @classmethod
    def _validate_json(cls, v: str) -> str:
        try:
            json.loads(v or "{}")
        except json.JSONDecodeError as exc:
            raise ValueError("ASANA_USER_MAP must be valid JSON") from exc
        return v

    @property
    def asana_user_map(self) -> dict:
        return json.loads(self.asana_user_map_raw or "{}")


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (loaded once per process)."""
    return Settings()
