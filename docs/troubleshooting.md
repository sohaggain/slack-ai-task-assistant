# Troubleshooting

## Slack Event Subscriptions verification fails

**Symptom:** Slack shows "Your URL didn't respond with the correct value"
when saving the Request URL.

**Fix:**
- Ensure the service is running and publicly reachable (e.g. via `ngrok`)
  *before* saving the URL in Slack's app settings.
- Confirm `SLACK_SIGNING_SECRET` in `.env` matches the value shown under
  **Basic Information → Signing Secret** in your Slack app.

## `401 Unauthorized` on every request

**Cause:** Signature verification failing.

**Checklist:**
- `SLACK_SIGNING_SECRET` is correct and has no trailing whitespace.
- Your reverse proxy (if any) is not modifying the raw request body before
  it reaches the app — signature verification hashes the exact raw bytes.
- Server clock is roughly in sync (NTP) — large clock drift will fail the
  timestamp tolerance check.

## Bot doesn't respond to messages at all

**Checklist:**
- The bot has been invited to the channel: `/invite @your-bot-name`.
- Event Subscriptions includes `message.channels` (or `message.groups` for
  private channels).
- Check `/health` — `ai_configured` and the relevant PM adapter should both
  be `true`.
- Check application logs for `slack_signature_rejected` or
  `intent_extraction_failed` events.

## "Couldn't create the task" reply

**Cause:** `IntegrationNotConfiguredError` — the resolved `pm_tool` (either
explicitly named in the message, or `DEFAULT_PM_TOOL`) is missing required
credentials.

**Fix:** Confirm the relevant adapter's environment variables are set
(`ASANA_ACCESS_TOKEN` + `ASANA_DEFAULT_PROJECT_GID`, or the Jira/ClickUp
equivalents) and restart the service.

## Task created but unassigned even though I mentioned someone

**Cause:** The assignee name in the Slack message could not be resolved via
the configured `*_USER_MAP`. This is intentional — the system never guesses
an assignee to avoid assigning work to the wrong person.

**Fix:** Add the mapping, e.g. in `.env`:

```
ASANA_USER_MAP={"sohag": "1201234567890"}
```

Keys are matched case-insensitively and with a leading `@` stripped.

## Duplicate tasks are being created

**Cause (most common):** Slack retried the webhook (e.g. because the
service took >3s to return `200 OK`) and the idempotency cache was reset
(process restarted, or multiple replicas each have their own in-memory
cache).

**Fix:** For multi-replica deployments, replace the in-memory
`_processed_event_ids` set in `src/main.py` with a shared store (Redis)
keyed by `event_id` with a short TTL (Slack retries are sent within
minutes).

## High latency / Slack shows a retry warning

Slack expects a `200 OK` acknowledgement quickly. If Claude or the PM API
is slow, consider:
- Acknowledging the webhook immediately and processing the AI/PM calls in a
  background task/queue (see "Future Improvements" in the README).
- Reducing `HTTP_TIMEOUT_SECONDS` so failures surface faster and get
  retried by `tenacity` sooner.

## Anthropic API errors

Check application logs for the `anthropic_api_error` event, which includes
the HTTP status code from Anthropic. Common causes: invalid/expired
`ANTHROPIC_API_KEY`, or rate limiting — see Anthropic's status page and
your account's rate limits at https://console.anthropic.com.
