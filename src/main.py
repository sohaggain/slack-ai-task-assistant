"""FastAPI entrypoint for the Slack AI Task Assistant.

Flow (per docs/architecture.md):
    Slack message event
      -> signature verification
      -> deduplication (Slack retries webhooks; event_id is used as an
         idempotency key)
      -> AI intent extraction (Claude, structured output)
      -> routing to the correct PM adapter (Asana / Jira / ClickUp)
      -> confirmation or error posted back to Slack
"""

from __future__ import annotations

import datetime as dt

from fastapi import FastAPI, Header, HTTPException, Request, status
from fastapi.responses import JSONResponse, PlainTextResponse

from src.ai.intent_extractor import IntentExtractor
from src.ai.schemas import CreateTaskIntent, UnsupportedIntent
from src.config import get_settings
from src.core.exceptions import (
    ExternalAPIError,
    IntegrationNotConfiguredError,
    InvalidSlackSignatureError,
    SlackAIAssistantError,
)
from src.core.logging_config import configure_logging, get_logger
from src.core.router import TaskRouter
from src.integrations.asana_adapter import AsanaAdapter
from src.integrations.clickup_adapter import ClickUpAdapter
from src.integrations.jira_adapter import JiraAdapter
from src.slack.client import SlackClient
from src.slack.verify import verify_slack_signature

settings = get_settings()
configure_logging(settings.log_level)
logger = get_logger(__name__)

app = FastAPI(
    title="Slack AI Task Assistant",
    description="Turns natural-language Slack messages into tasks in Asana, Jira, or ClickUp.",
    version="1.0.0",
)

# --- Wire up dependencies (simple manual DI; swap for a container if the app grows) ---
_intent_extractor = IntentExtractor(api_key=settings.anthropic_api_key, model=settings.ai_model) if settings.anthropic_api_key else None
_slack_client = SlackClient(bot_token=settings.slack_bot_token, timeout=settings.http_timeout_seconds)
_adapters = {
    "asana": AsanaAdapter(
        access_token=settings.asana_access_token,
        default_project_gid=settings.asana_default_project_gid,
        default_workspace_gid=settings.asana_default_workspace_gid,
        user_map=settings.asana_user_map,
        timeout=settings.http_timeout_seconds,
    ),
    "jira": JiraAdapter(
        base_url=settings.jira_base_url,
        email=settings.jira_email,
        api_token=settings.jira_api_token,
        default_project_key=settings.jira_default_project_key,
        timeout=settings.http_timeout_seconds,
    ),
    "clickup": ClickUpAdapter(
        api_token=settings.clickup_api_token,
        default_list_id=settings.clickup_default_list_id,
        timeout=settings.http_timeout_seconds,
    ),
}
_router = TaskRouter(adapters=_adapters, default_tool=settings.default_pm_tool)

# Simple in-memory idempotency cache (event_id -> True). For production,
# replace with Redis so it survives restarts / works across replicas.
_processed_event_ids: set[str] = set()


@app.get("/health", tags=["ops"])
def health_check() -> dict:
    """Liveness/readiness probe. Does not call any external service."""
    return {
        "status": "ok",
        "ai_configured": _intent_extractor is not None,
        "pm_adapters_configured": {name: adapter.is_configured() for name, adapter in _adapters.items()},
    }


@app.post("/slack/events", tags=["slack"])
async def slack_events(
    request: Request,
    x_slack_request_timestamp: str | None = Header(default=None),
    x_slack_signature: str | None = Header(default=None),
):
    """Slack Events API webhook.

    Handles:
    - `url_verification` handshake (required once, when the endpoint is
      registered in the Slack app config).
    - `event_callback` events of type `message` from channels the bot is in.
    """
    raw_body = await request.body()

    try:
        verify_slack_signature(
            signing_secret=settings.slack_signing_secret,
            request_body=raw_body,
            timestamp_header=x_slack_request_timestamp,
            signature_header=x_slack_signature,
            tolerance_seconds=settings.slack_request_timestamp_tolerance,
        )
    except InvalidSlackSignatureError as exc:
        logger.warning("slack_signature_rejected", reason=str(exc))
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Slack signature") from exc

    payload = await request.json()

    if payload.get("type") == "url_verification":
        return PlainTextResponse(payload.get("challenge", ""))

    if settings.slack_allowed_team_id and payload.get("team_id") != settings.slack_allowed_team_id:
        logger.warning("slack_event_rejected_team_mismatch", team_id=payload.get("team_id"))
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Team not allowed")

    event_id = payload.get("event_id")
    if event_id:
        if event_id in _processed_event_ids:
            logger.info("duplicate_event_ignored", event_id=event_id)
            return JSONResponse({"ok": True, "duplicate": True})
        _processed_event_ids.add(event_id)

    event = payload.get("event", {})
    if event.get("type") != "message" or event.get("bot_id"):
        # Ignore non-message events and messages sent by bots (including ourselves)
        # to avoid infinite loops.
        return JSONResponse({"ok": True})

    _handle_message_event(event)
    return JSONResponse({"ok": True})


def _handle_message_event(event: dict) -> None:
    channel = event.get("channel")
    text = event.get("text", "")
    user = event.get("user", "unknown")
    thread_ts = event.get("thread_ts") or event.get("ts")

    if not text.strip():
        return

    if _intent_extractor is None:
        logger.error("ai_not_configured")
        _safe_reply(channel, thread_ts, "AI is not configured on this deployment yet.")
        return

    try:
        extracted = _intent_extractor.extract(
            message_text=text,
            sender_display_name=user,
            reference_date=dt.datetime.now(dt.timezone.utc).date(),
        )
    except ExternalAPIError as exc:
        logger.error("intent_extraction_failed", error=str(exc))
        _safe_reply(channel, thread_ts, "Sorry, I couldn't process that message right now. Please try again shortly.")
        return

    if isinstance(extracted.intent, UnsupportedIntent):
        if extracted.intent.clarification_needed:
            _safe_reply(channel, thread_ts, f"🤔 {extracted.intent.clarification_needed}")
        return

    intent: CreateTaskIntent = extracted.intent

    try:
        result = _router.route(intent, source_channel=channel, source_thread_ts=thread_ts, requested_by=user)
    except IntegrationNotConfiguredError as exc:
        logger.warning("pm_tool_not_configured", error=str(exc))
        _safe_reply(channel, thread_ts, f"⚠️ Couldn't create the task: {exc}")
        return
    except ExternalAPIError as exc:
        logger.error("task_creation_failed", error=str(exc))
        _safe_reply(channel, thread_ts, "⚠️ I understood the request, but creating the task failed. Please try again.")
        return

    confirmation = f"✅ Created *{intent.title}* in {result.pm_tool.title()}"
    if result.url:
        confirmation += f": {result.url}"
    _safe_reply(channel, thread_ts, confirmation)


def _safe_reply(channel: str | None, thread_ts: str | None, text: str) -> None:
    """Post a reply to Slack, swallowing failures so a Slack outage never
    crashes the webhook handler (Slack would just keep retrying otherwise)."""
    if not channel:
        return
    try:
        _slack_client.post_message(channel=channel, text=text, thread_ts=thread_ts)
    except SlackAIAssistantError as exc:
        logger.error("slack_reply_failed", error=str(exc))
