# Slack AI Task Assistant

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688)
![Anthropic Claude](https://img.shields.io/badge/AI-Claude-D97757)
![Docker](https://img.shields.io/badge/Docker-Ready-2496ED)
![License](https://img.shields.io/badge/License-MIT-green)

An AI-powered Slack bot that turns natural-language messages into real
project-management tasks — in Asana, Jira, or ClickUp — automatically.

> *"Create a task for Sohag to review this document tomorrow."*
> → the assistant understands the request and creates the task, assignee,
> and due date, then confirms in the Slack thread.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Business Problem](#business-problem)
- [Solution](#solution)
- [Key Features](#key-features)
- [Use Cases](#use-cases)
- [System Architecture](#system-architecture)
- [Workflow](#workflow)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Environment Variables](#environment-variables)
- [API Documentation](#api-documentation)
- [AI Architecture](#ai-architecture)
- [Testing](#testing)
- [Security](#security)
- [Error Handling](#error-handling)
- [Monitoring & Observability](#monitoring--observability)
- [Cost Considerations](#cost-considerations)
- [Limitations](#limitations)
- [Future Improvements](#future-improvements)
- [Screenshots](#screenshots)
- [Demo Video](#demo-video)
- [Live Demo](#live-demo)
- [Author](#author)
- [License](#license)

---

## Project Overview

Teams constantly generate action items inside Slack conversations, but
turning "someone should really look at this" into an actual tracked task
requires switching apps, typing it out again, and manually assigning it.
**Slack AI Task Assistant** closes that gap: it listens to messages in
channels it's invited to, uses Claude to determine whether a message is a
task request, and — if so — creates a properly titled, assigned, and dated
task in the team's existing PM tool, without anyone leaving Slack.

## Business Problem

- Action items mentioned in chat get lost or forgotten.
- Manually re-typing the same request into Asana/Jira/ClickUp is friction
  that causes tasks to never get created.
- Teams already use multiple PM tools; a solution tied to only one tool
  doesn't fit most real organizations.

## Solution

A lightweight FastAPI service subscribes to Slack's Events API, extracts a
structured task intent using Claude's tool-calling (structured output)
capability, and routes the request to the correct PM tool through a clean
adapter layer — so the same natural-language message works regardless of
which tool a given team or channel uses.

## Key Features

- **Natural language → structured task** using Claude tool calling (not
  regex/keyword matching).
- **Multi-tool routing**: Asana, Jira, and ClickUp supported out of the box
  via a common adapter interface; adding a new tool doesn't touch AI or
  routing logic.
- **Assignee & due-date resolution**: relative dates ("tomorrow", "next
  Friday") are resolved to absolute dates; assignee names are mapped to
  real PM-tool user IDs.
- **Security-first webhook handling**: HMAC signature verification, replay
  protection, and idempotent event processing.
- **Graceful degradation**: unclear messages are ignored or met with a
  clarifying question rather than a wrong task being created.
- **Structured JSON logging** for observability without exposing message
  content or secrets.
- **Fully tested**: unit + integration test suite with mocked external
  APIs, runnable in CI without live credentials.

## Use Cases

- A manager asks in `#project-updates`: *"Create a task for Maria to send
  the client the updated proposal by Friday"* → task appears in Jira,
  assigned, due Friday.
- A team member flags a bug in a thread: *"Someone needs to fix the login
  redirect on ClickUp"* → task created in ClickUp, unassigned (name not
  given), confirmation posted in-thread.
- Casual chat ("lol that meeting ran long") is correctly ignored — no task
  is created.

## System Architecture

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

Full architecture notes, including a sequence diagram, are in
[`docs/architecture.md`](docs/architecture.md).

## Workflow

```text
Slack message
  ↓
Signature verification + idempotency check
  ↓
AI intent extraction (Claude, forced structured output)
  ↓
Routing decision (Asana / Jira / ClickUp)
  ↓
Task created via the tool's REST API
  ↓
Confirmation posted back to the Slack thread
```

## Tech Stack

| Category | Technology |
|---|---|
| Language | Python 3.12 |
| Backend | FastAPI, Pydantic v2, Uvicorn |
| AI | Anthropic Claude (tool calling / structured output) |
| Integrations | Slack Events API + Web API, Asana REST API, Jira Cloud REST API v3, ClickUp REST API v2 |
| Reliability | `tenacity` (retry with backoff), `httpx` |
| Observability | `structlog` (structured JSON logs) |
| Testing | `pytest`, `pytest-asyncio`, `respx` (HTTP mocking) |
| DevOps | Docker, Docker Compose, GitHub Actions CI |
| Security | HMAC-SHA256 request verification, environment-based secrets |

## Project Structure

```text
slack-ai-task-assistant/
├── src/
│   ├── main.py                 # FastAPI app, webhook handler, orchestration
│   ├── config.py                # Environment-based settings (pydantic-settings)
│   ├── slack/
│   │   ├── verify.py             # HMAC signature verification
│   │   └── client.py             # Slack chat.postMessage wrapper
│   ├── ai/
│   │   ├── intent_extractor.py   # Claude tool-calling intent extraction
│   │   └── schemas.py            # Structured-output contracts (guardrails)
│   ├── integrations/
│   │   ├── base.py               # Adapter interface
│   │   ├── asana_adapter.py
│   │   ├── jira_adapter.py
│   │   └── clickup_adapter.py
│   ├── core/
│   │   ├── router.py             # Selects + invokes the right adapter
│   │   ├── logging_config.py
│   │   └── exceptions.py
│   └── models/
│       └── task.py               # Tool-agnostic task request/result models
├── prompts/                    # Versioned AI prompts, documented separately
├── tests/
│   ├── unit/
│   └── integration/
├── docs/                       # Architecture, API, setup, security, testing, troubleshooting
├── docker/                     # Dockerfile + docker-compose.yml
├── .github/workflows/ci.yml    # Lint, type-check, test, build
└── scripts/run_local.sh
```

## Installation

Full walkthrough in [`docs/setup.md`](docs/setup.md). Quick start:

```bash
git clone <YOUR_GITHUB_URL>/slack-ai-task-assistant.git
cd slack-ai-task-assistant
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in Slack, Anthropic, and PM tool credentials
uvicorn src.main:app --reload --port 8000
```

Or with Docker:

```bash
docker compose -f docker/docker-compose.yml up --build
```

### Prerequisites

- Python 3.12+
- A Slack workspace + custom Slack app (bot scopes: `chat:write`,
  `channels:history`)
- Anthropic API key
- At least one PM tool credential (Asana / Jira / ClickUp)

## Environment Variables

See [`.env.example`](.env.example) for the complete, commented list. Key
variables:

| Variable | Purpose |
|---|---|
| `SLACK_SIGNING_SECRET` | Verifies webhook authenticity |
| `SLACK_BOT_TOKEN` | Used to post confirmation replies |
| `ANTHROPIC_API_KEY` | Claude API access |
| `AI_MODEL` | Claude model identifier |
| `DEFAULT_PM_TOOL` | Fallback tool when the message doesn't name one |
| `ASANA_ACCESS_TOKEN` / `JIRA_API_TOKEN` / `CLICKUP_API_TOKEN` | Per-tool credentials |

Never commit a real `.env` file — it is excluded via `.gitignore`.

## API Documentation

Full endpoint reference (requests, responses, error codes) in
[`docs/api.md`](docs/api.md). FastAPI also serves live Swagger docs at
`/docs` when the service is running.

## AI Architecture

- **Model:** Anthropic Claude, called via the Messages API with
  `tool_choice` forced to a single `extract_intent` tool — the model cannot
  return free text, only a schema-constrained structured object.
- **Prompting:** a versioned system prompt (`prompts/system_prompt.txt`)
  instructs the model to treat the Slack message strictly as data, resolve
  relative dates against a supplied `reference_date`, and return an
  `unsupported` intent rather than guess when information is missing.
- **Guardrails:** every AI response is re-validated with Pydantic
  (`src/ai/schemas.py`) before it can trigger any external API call — the
  AI proposes, the application layer disposes.
- **No autonomous tool execution:** the AI never calls Slack, Asana, Jira,
  or ClickUp APIs directly; it only returns data that deterministic code
  acts on. This bounds AI agency intentionally — see
  [`docs/security.md`](docs/security.md).

Detailed reasoning and the exact prompt template are in
[`prompts/intent_extraction_prompt.txt`](prompts/intent_extraction_prompt.txt).

## Testing

```bash
pip install -r requirements.txt -r requirements-dev.txt
pytest --cov=src --cov-report=term-missing
```

Covers signature verification, intent parsing, all three PM adapters
(mocked HTTP via `respx`), and a full webhook-to-confirmation integration
test. Full strategy in [`docs/testing.md`](docs/testing.md).

## Security

HMAC request verification, replay protection, idempotent event handling,
constrained AI output, and no hardcoded secrets. Full threat-model table in
[`docs/security.md`](docs/security.md).

## Error Handling

- Typed exceptions (`src/core/exceptions.py`) distinguish signature
  failures, unconfigured integrations, and external API failures.
- All external calls (Slack, Anthropic, Asana, Jira, ClickUp) use bounded
  retries with exponential backoff (`tenacity`).
- Failures never crash the webhook handler — the user always gets either a
  successful confirmation or a clear, specific error message in Slack.
- Duplicate Slack webhook deliveries are deduplicated via `event_id`.

## Monitoring & Observability

- Structured JSON logs (`structlog`) for every key event: signature
  rejections, intent extraction results, routing decisions, task creation
  outcomes, and downstream API failures — without logging message content
  or secrets.
- `/health` endpoint reports AI and per-adapter configuration status for
  readiness checks.
- Recommended next step for production: ship logs to CloudWatch/Datadog and
  add request tracing (see Future Improvements).

## Cost Considerations

- **Anthropic API**: billed per token; each intent extraction call uses a
  short system prompt + one Slack message (typically well under 1K input
  tokens, ~100–300 output tokens). Actual cost depends on your Claude plan
  and message volume — check current pricing at
  https://www.anthropic.com/pricing before estimating at scale.
- **Asana/Jira/ClickUp APIs**: free within each platform's standard API
  rate limits for typical team usage.
- **Infrastructure**: a single small container (e.g. 0.5 vCPU / 512MB) is
  sufficient for moderate Slack traffic; this service is stateless and
  scales horizontally if needed.
- No specific dollar benchmark is claimed here — actual cost should be
  measured against your workspace's real message volume.

## Limitations

- Assignee resolution relies on a static name→ID map per tool, not a live
  Slack-to-PM-tool user directory sync.
- The in-memory idempotency cache does not survive restarts or work across
  multiple replicas (documented fix: move to Redis).
- No application-level rate limiting yet (relies on Slack's own rate
  limits and infrastructure-level controls).
- Single-workspace-per-deployment model; no multi-tenant admin UI.
- No automated AI-output evaluation pipeline against live Claude calls yet
  (only mocked-response unit/integration tests run in CI).

## Future Improvements

- Move idempotency + assignee mapping to Redis/PostgreSQL for multi-replica
  deployments and self-service configuration.
- Add a background task queue (e.g. Celery/RQ) so the webhook can ack
  instantly and process AI + PM calls asynchronously.
- Add Slack Block Kit interactive confirmation ("Assign to X? [Confirm]
  [Edit]") for human-in-the-loop review before task creation.
- Add a live AI-evaluation pipeline against a labeled message set.
- Add per-user/per-team rate limiting and usage dashboards.
- Support additional PM tools (Trello, Monday.com, Linear) via the existing
  adapter interface.

## Screenshots

Screenshots are not yet included in this repository. Planned captures (see
Demo Video Plan below):

```text
docs/screenshots/01-slack-task-request.png
docs/screenshots/02-slack-confirmation.png
docs/screenshots/03-asana-task-created.png
docs/screenshots/04-jira-task-created.png
docs/screenshots/05-clickup-task-created.png
docs/screenshots/06-health-endpoint.png
docs/screenshots/07-swagger-docs.png
docs/screenshots/08-ci-pipeline-passing.png
```

## Demo Video

`Demo video will be added after implementation is deployed.`

## Live Demo

`Live demo: Not publicly deployed yet.`

## Author

**Sohag Gain**
AI Automation Engineer | AI Agent Engineer | AI Solutions Builder | Entrepreneur

- Website: https://sohaggain.com
- GitHub: https://github.com/sohaggain
- LinkedIn: https://www.linkedin.com/in/sohaggain/

## License

MIT License — see [`LICENSE`](LICENSE). Free to use, modify, and
distribute with attribution.
