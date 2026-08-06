# API Documentation

This service exposes two HTTP endpoints. FastAPI also auto-generates
interactive OpenAPI/Swagger docs at `/docs` and `/redoc` when running.

---

## `GET /health`

Liveness/readiness probe. Does not call any external service, safe for load
balancer health checks and Docker `HEALTHCHECK`.

**Authentication:** none required.

**Response `200 OK`:**

```json
{
  "status": "ok",
  "ai_configured": true,
  "pm_adapters_configured": {
    "asana": true,
    "jira": false,
    "clickup": false
  }
}
```

---

## `POST /slack/events`

Slack Events API webhook. Register this URL under **Event Subscriptions**
in your Slack app configuration.

**Authentication:** Slack request signing (HMAC-SHA256).
See `docs/security.md` for details.

**Headers (required):**

| Header | Description |
|---|---|
| `X-Slack-Request-Timestamp` | Unix timestamp the request was signed at |
| `X-Slack-Signature` | `v0=<hex hmac-sha256>` signature |

### 1. URL verification (one-time handshake)

**Request body:**

```json
{
  "type": "url_verification",
  "challenge": "3eZbrw1aBm2rZgRNFdxV2595E9CY3gmdALWMmHkvFXO7tYXAYM8P"
}
```

**Response `200 OK`** — plain text, echoing the challenge:

```
3eZbrw1aBm2rZgRNFdxV2595E9CY3gmdALWMmHkvFXO7tYXAYM8P
```

### 2. Message event

**Request body (abbreviated):**

```json
{
  "type": "event_callback",
  "team_id": "T0123456",
  "event_id": "Ev0123ABCDE",
  "event": {
    "type": "message",
    "channel": "C0123456",
    "user": "U0123456",
    "ts": "1699999999.000100",
    "text": "Create a task for Sohag to review this document tomorrow."
  }
}
```

**Response `200 OK`:**

```json
{ "ok": true }
```

The actual task-creation result is **not** returned synchronously in the
HTTP response (Slack expects a fast ack). Instead, the assistant posts a
confirmation or error message back into the same Slack thread.

**Error responses:**

| Status | Meaning |
|---|---|
| `401 Unauthorized` | Missing or invalid Slack signature |
| `403 Forbidden` | `team_id` does not match `SLACK_ALLOWED_TEAM_ID` |
| `422 Unprocessable Entity` | Malformed JSON body |

### Example: successful confirmation posted to Slack

```
✅ Created *Review Q3 pricing document* in Asana: https://app.asana.com/0/12345/999
```

### Example: PM tool not configured

```
⚠️ Couldn't create the task: 'jira' is not available or not fully configured on this deployment.
```

---

## Interactive docs

When the service is running locally or in any environment, Swagger UI is
available at:

```
GET /docs
GET /redoc
GET /openapi.json
```
