"""Thin wrapper around the Slack Web API for the operations this assistant
needs (posting confirmation/error replies back into the channel or thread).
"""

from __future__ import annotations

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from src.core.exceptions import ExternalAPIError
from src.core.logging_config import get_logger

logger = get_logger(__name__)

SLACK_API_BASE = "https://slack.com/api"


class SlackClient:
    def __init__(self, bot_token: str, timeout: float = 10.0, max_retries: int = 3):
        self._token = bot_token
        self._timeout = timeout
        self._max_retries = max_retries

    @retry(reraise=True, stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=6))
    def post_message(self, channel: str, text: str, thread_ts: str | None = None) -> None:
        """Post a message (e.g. task-created confirmation or an error notice)."""
        payload = {"channel": channel, "text": text}
        if thread_ts:
            payload["thread_ts"] = thread_ts

        headers = {"Authorization": f"Bearer {self._token}", "Content-Type": "application/json; charset=utf-8"}

        with httpx.Client(timeout=self._timeout) as client:
            response = client.post(f"{SLACK_API_BASE}/chat.postMessage", json=payload, headers=headers)

        data = response.json()
        if not data.get("ok"):
            logger.error("slack_post_message_failed", error=data.get("error"))
            raise ExternalAPIError("slack", data.get("error", "unknown error"), status_code=response.status_code)
