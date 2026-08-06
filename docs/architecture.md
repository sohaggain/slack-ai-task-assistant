# Architecture

## Overview

Slack AI Task Assistant listens for Slack messages, uses Claude to decide
whether a message is a task request, and — if so — creates the task in the
appropriate project-management tool (Asana, Jira, or ClickUp), then confirms
back in the Slack thread.

## System Diagram

```mermaid
flowchart TD
    U[Slack User] -->|message| S[Slack Workspace]
    S -->|Events API webhook| API[FastAPI /slack/events]
    API --> V{Signature valid?}
    V -- no --> R401[401 Unauthorized]
    V -- yes --> D{Duplicate event_id?}
    D -- yes --> ACK1[200 OK - ignored]
    D -- no --> IE[Intent Extractor - Claude tool calling]
    IE --> C{action}
    C -- unsupported --> RB[Reply: clarification or nothing]
    C -- create_task --> RT[Task Router]
    RT --> AD{pm_tool}
    AD -- asana --> ASN[Asana Adapter]
    AD -- jira --> JIR[Jira Adapter]
    AD -- clickup --> CLK[ClickUp Adapter]
    ASN --> EXT1[(Asana API)]
    JIR --> EXT2[(Jira API)]
    CLK --> EXT3[(ClickUp API)]
    ASN --> CONF[Confirmation message]
    JIR --> CONF
    CLK --> CONF
    CONF --> SLK[Slack chat.postMessage]
    SLK --> U
```

## Request Flow (end to end)

1. A user posts a message in a Slack channel the bot is a member of, e.g.
   *"Create a task for Sohag to review this document tomorrow."*
2. Slack's Events API sends a signed `event_callback` webhook to
   `POST /slack/events`.
3. `src/slack/verify.py` validates the HMAC-SHA256 signature and the request
   timestamp (replay-attack protection) before any payload processing.
4. `event_id` is checked against an idempotency cache — Slack retries
   webhooks on timeout, and this prevents duplicate task creation.
5. The raw message text, the sender, and the current date are sent to Claude
   (`src/ai/intent_extractor.py`) with `tool_choice` forced to a single
   `extract_intent` tool — the model **must** return structured data, never
   free text.
6. The structured output is validated again with Pydantic
   (`src/ai/schemas.py`). If the action is `unsupported`, the assistant
   either stays silent or asks a clarifying question.
7. If the action is `create_task`, `TaskRouter` (`src/core/router.py`)
   selects the adapter (explicit tool mention in the message, otherwise
   `DEFAULT_PM_TOOL`) and calls `create_task()`.
8. The adapter calls the relevant external API (Asana / Jira / ClickUp),
   with retries (`tenacity`) on transient failures.
9. A confirmation (or a clear error) is posted back into the Slack thread.

## Component Responsibilities

| Component | Responsibility |
|---|---|
| `src/main.py` | HTTP layer, webhook handling, wiring, orchestration |
| `src/slack/verify.py` | Slack request authenticity verification |
| `src/slack/client.py` | Sending messages back to Slack |
| `src/ai/intent_extractor.py` | Natural language → structured intent (Claude) |
| `src/ai/schemas.py` | Structured-output contracts / guardrails |
| `src/core/router.py` | Decides which PM adapter handles a given intent |
| `src/integrations/*_adapter.py` | Tool-specific API calls (Asana/Jira/ClickUp) |
| `src/config.py` | Environment-based configuration |
| `src/core/exceptions.py` | Typed error handling across layers |
| `src/core/logging_config.py` | Structured JSON logging |

## Why this architecture

- **Adapter pattern for PM tools** — adding Trello, Monday.com, or a custom
  internal tracker later means writing one new adapter class; no other code
  changes.
- **AI is constrained, not autonomous** — Claude only ever fills a typed
  schema. It cannot call external APIs directly, cannot choose to run
  arbitrary code, and its output is re-validated with Pydantic before any
  side effect happens. This bounds AI agency deliberately (see
  `docs/security.md`).
- **Idempotency at the edge** — deduplicating on Slack's `event_id` avoids
  the most common real-world bug in Slack bots: duplicate task creation
  caused by Slack's automatic webhook retries.
- **Stateless service** — no session state is kept beyond the in-memory
  idempotency set, so the service can be horizontally scaled behind a load
  balancer (swap the in-memory set for Redis for multi-replica deployments).

## Data Flow Summary

```mermaid
sequenceDiagram
    participant Slack
    participant API as FastAPI
    participant Claude
    participant Router as TaskRouter
    participant PM as PM Adapter (Asana/Jira/ClickUp)

    Slack->>API: POST /slack/events (signed)
    API->>API: verify signature + dedupe event_id
    API->>Claude: system_prompt + message (forced tool_choice)
    Claude-->>API: extract_intent(action, title, assignee, due_date, ...)
    API->>API: validate with Pydantic
    API->>Router: route(intent)
    Router->>PM: create_task(TaskRequest)
    PM-->>Router: TaskResult(task_id, url)
    Router-->>API: TaskResult
    API->>Slack: chat.postMessage (confirmation)
```

## Assumptions

- The Slack app is installed as a **bot user** with `chat:write`,
  `channels:history` (or `groups:history` for private channels), and event
  subscriptions for `message.channels` (add `message.groups` for private
  channels).
- One Slack workspace maps to one deployment/config (multi-tenant support is
  listed under Future Improvements).
- Assignee resolution uses a static name→ID map per tool (`ASANA_USER_MAP`,
  etc.) rather than a live Slack-user-to-PM-user directory sync — sufficient
  for a single team, documented as a limitation for larger orgs.
