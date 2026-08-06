# Testing Strategy

## Levels of testing

| Level | Location | What it covers |
|---|---|---|
| Unit | `tests/unit/` | Signature verification, intent extraction parsing, individual PM adapters |
| Integration | `tests/integration/` | Full `/slack/events` request → AI → adapter → Slack reply flow, with external HTTP mocked via `respx` |

## Running tests

```bash
pip install -r requirements.txt -r requirements-dev.txt
pytest --cov=src --cov-report=term-missing
```

Run a single file:

```bash
pytest tests/unit/test_slack_verify.py -v
```

## What is mocked vs. real

- **Anthropic API**: mocked at the `client.messages.create` call boundary
  (`monkeypatch`) so tests are deterministic and free — no real LLM calls
  happen in CI.
- **Asana / Jira / ClickUp / Slack HTTP APIs**: mocked with `respx`
  (an HTTPX-native mocking library), asserting on the exact outgoing request
  as well as the parsed result.
- **FastAPI app**: exercised with `TestClient`/`httpx` against the real
  in-process ASGI app — this is a genuine integration test of the routing,
  signature verification, and orchestration logic, not just isolated units.

## Key test cases covered

- Valid/invalid/missing Slack signatures.
- Replay protection (stale timestamp rejected).
- Tampered request body rejected (signature mismatch).
- Successful `create_task` intent → Asana task created → Slack confirmation
  posted.
- `unsupported` intent → no task created.
- Duplicate `event_id` → second request short-circuited (idempotency).
- PM adapter not configured → user gets a clear error message, no
  unhandled exception.
- Downstream API error (Asana 400) → wrapped as `ExternalAPIError`, does
  not crash the request handler.

## AI evaluation (recommended next step for production)

Because LLM outputs are inherently non-deterministic beyond what unit tests
with mocked responses cover, a production deployment should add:

- A small labeled "golden set" of real Slack messages with expected
  extracted intents (title, assignee, due date), run against the *actual*
  Claude API on a schedule (not in every CI run, to control cost).
- Tracking of extraction confidence over time and a threshold below which
  the assistant asks for clarification instead of acting.
- Periodic manual review of a sample of real messages vs. extracted
  intents to catch drift.

This is documented as a **future improvement** (see README) rather than
implemented in this version, since it requires live API credentials and
recurring cost.

## Manual / exploratory testing checklist

- [ ] Post a clear task request → task created, confirmation posted.
- [ ] Post an ambiguous message ("maybe someone should look at this") →
      assistant asks for clarification or stays silent.
- [ ] Post a question ("what's the deploy status?") → no task created.
- [ ] Mention an unknown assignee → task created unassigned, no crash.
- [ ] Mention a specific tool ("in Jira") → routed to Jira, not the default.
- [ ] Simulate Slack retry (same `event_id` twice) → only one task created.
- [ ] Temporarily revoke the PM tool's API token → user receives a clear
      error message instead of a silent failure.
