# Portfolio, Resume & Interview Materials

Supplementary content for using this project professionally. Not required
to run the project — kept here so the repository itself is the single
source of truth for all project collateral.

---

## Repository Metadata

**Repository name:** `slack-ai-task-assistant`

**Repository description (GitHub, ≤160 chars):**
> AI Slack bot that turns natural-language messages into tasks in Asana, Jira, or ClickUp using Claude tool calling and FastAPI.

**Recommended GitHub topics:**
`ai-agent` `slack-bot` `claude-api` `fastapi` `python` `automation`
`business-automation` `asana-api` `jira-api` `clickup-api` `tool-calling`
`webhook` `n8n-alternative` `ai-automation`

**Project maturity:** MVP / Development — implemented, unit/integration
tested with mocked external services; not yet deployed to a live
environment or run against real Slack/PM traffic.

---

## Screenshot Plan

Capture after a working local or deployed run:

```text
01-slack-task-request.png       - The raw Slack message being sent
02-slack-confirmation.png       - The ✅ confirmation reply in-thread
03-asana-task-created.png       - The resulting task open in Asana
04-jira-task-created.png        - The resulting task open in Jira (if configured)
05-clickup-task-created.png     - The resulting task open in ClickUp (if configured)
06-health-endpoint.png          - GET /health JSON response
07-swagger-docs.png             - FastAPI /docs interactive API page
08-ci-pipeline-passing.png      - GitHub Actions run, green checkmarks
```

Save into `docs/screenshots/` with these exact filenames, then reference
them in the README's Screenshots section.

---

## Demo Video Script (target: 2–3 minutes)

**0:00–0:20 — Problem**
"Teams lose action items inside Slack conversations because creating a real
task means switching apps and retyping everything. This assistant closes
that gap."

**0:20–0:40 — Architecture**
Show the architecture diagram from the README. Explain: Slack webhook →
signature verification → Claude structured extraction → adapter routing →
Asana/Jira/ClickUp → confirmation back in Slack.

**0:40–2:00 — Live demo**
1. Post: *"Create a task for [name] to review the proposal by Friday"* in
   Slack.
2. Show the ✅ confirmation appear in-thread within seconds.
3. Switch to Asana (or Jira/ClickUp) and show the task created with the
   correct title, assignee, and due date.
4. Post an ambiguous message (e.g. "haha that was wild") and show nothing
   is created — demonstrating the guardrails.

**2:00–2:30 — Technology**
Briefly mention: FastAPI, Claude tool calling, adapter pattern for
multi-tool support, HMAC signature verification, pytest test suite, CI
pipeline.

**2:30–3:00 — Business value**
"This is designed to reduce the manual step of turning conversation into
tracked work, and it's built so any additional PM tool can be added without
touching the AI or webhook logic."

---

## Portfolio Content (sohaggain.com)

**Project Title:** Slack AI Task Assistant

**One-line description:** AI-powered Slack bot that converts natural
language into real tasks in Asana, Jira, or ClickUp using Claude tool
calling.

**Problem:** Action items raised in Slack conversations are frequently lost
because creating a tracked task requires manually switching to a separate
PM tool.

**Solution:** A FastAPI service listens to Slack messages, uses Claude's
structured tool-calling to extract a task intent (title, assignee, due
date, priority), and routes it to the correct PM tool through a pluggable
adapter layer, then confirms back in Slack.

**Key Features:**
- Natural language to structured task via Claude tool calling
- Multi-tool routing (Asana / Jira / ClickUp) via a common adapter interface
- Secure webhook handling (HMAC verification, replay protection, idempotency)
- Full automated test suite + CI pipeline

**Tech Stack:** Python, FastAPI, Anthropic Claude, Slack Events API,
Asana/Jira/ClickUp REST APIs, Docker, GitHub Actions

**Architecture summary:** Slack Events API → FastAPI webhook (verified &
deduplicated) → Claude structured intent extraction → adapter-based routing
→ PM tool REST API → Slack confirmation reply.

**Business value:** Designed to reduce the manual effort of converting
Slack conversation into tracked work, and to support teams using different
PM tools without separate integrations.

**GitHub:** [YOUR_GITHUB_URL]/slack-ai-task-assistant
**Live Demo:** Not publicly deployed yet.
**Demo Video:** To be added after recording.
**Project Category:** AI Automation / Integration Project
**Difficulty:** Intermediate–Advanced
**Skills demonstrated:** AI agent/tool-calling design, webhook security,
adapter-pattern architecture, API integration, automated testing, CI/CD.

---

## Resume Project Entry

**Slack AI Task Assistant**
AI-powered Slack bot that converts natural-language messages into tracked
tasks across Asana, Jira, and ClickUp.

- Designed and built a FastAPI webhook service integrating Slack's Events
  API with Claude's structured tool-calling to reliably extract task
  intent (title, assignee, due date, priority) from unstructured chat
  messages.
- Implemented a pluggable adapter architecture for Asana, Jira, and
  ClickUp, allowing new project-management integrations to be added
  without modifying AI or routing logic.
- Engineered production-oriented reliability controls: HMAC webhook
  signature verification with replay protection, idempotent event
  processing, and retry-with-backoff for all external API calls.
- Constrained AI output to a strict Pydantic-validated schema to prevent
  unsupported or hallucinated actions from reaching downstream systems.
- Built an automated test suite (unit + integration, mocked external APIs)
  and a GitHub Actions CI pipeline covering lint, type-check, test, and
  Docker build.

---

## LinkedIn Project Description

**Problem:** Teams lose track of action items raised in Slack because
creating a real task means leaving the conversation and retyping it
elsewhere.

**Solution:** I built an AI Slack assistant that reads messages, uses
Claude's tool-calling to extract a structured task (title, assignee, due
date), and creates it directly in Asana, Jira, or ClickUp — then confirms
back in the thread.

**Technologies:** Python, FastAPI, Anthropic Claude (tool calling), Slack
Events API, Asana/Jira/ClickUp REST APIs, Docker, GitHub Actions.

**Key capability:** The AI never calls external systems directly — it only
returns a schema-validated intent, which a deterministic router then acts
on. This keeps the system auditable and safe from unsupported actions.

GitHub: [YOUR_GITHUB_URL]/slack-ai-task-assistant (demo video to follow)

---

## Interview Preparation

### Project-specific questions

1. **Why did you use forced tool-calling instead of asking Claude to return JSON in plain text?**
   Forced tool use (`tool_choice`) guarantees the response matches a
   declared schema at the API level, rather than relying on the model to
   "remember" to format as JSON and then parsing it with regex — which is
   both more reliable and removes a whole class of parsing bugs.

2. **Why an adapter pattern for Asana/Jira/ClickUp instead of if/else branches?**
   The adapter pattern isolates tool-specific logic (auth, field mapping,
   API quirks) behind one interface. Adding a new tool means writing one
   new class, not touching routing, AI, or webhook code — lower risk, more
   testable in isolation.

3. **How do you prevent duplicate task creation?**
   Slack retries webhooks if it doesn't get an ack in time. I dedupe on the
   payload's `event_id` in a cache before any processing happens, so a
   retried delivery is a no-op.

4. **What happens if the Asana API is down?**
   The call is wrapped in `tenacity` retries with exponential backoff; if
   it still fails, the exception is caught, logged, and a clear error
   message is posted to Slack instead of the request hanging or crashing.

5. **How do you handle authentication for the webhook?**
   Slack signs every request with the app's signing secret; I verify the
   HMAC-SHA256 signature over the raw request body plus a timestamp check
   to prevent replay attacks, before parsing anything from the payload.

6. **What if the AI misunderstands the message?**
   The system prompt instructs the model to return an `unsupported` intent
   (optionally with a clarifying question) rather than guess, and the
   confidence score is available to add a stricter threshold if needed.

7. **How do you resolve "assign to Sohag" to an actual Asana user?**
   Through a configured name→user-ID map per tool. If the name isn't in the
   map, the task is created unassigned rather than guessing — an incorrect
   assignment is worse than no assignment.

8. **Why not let the AI call the Asana API directly (agentic tool use)?**
   For this use case, deterministic routing is safer and more debuggable:
   every task creation follows an auditable code path, and the AI's only
   power is to *propose* structured data, not to *execute* anything.

9. **How would you extend this to Microsoft Teams instead of Slack?**
   Add a new webhook handler that verifies Teams' request format and maps
   its message payload into the same internal flow — the AI extraction and
   PM adapters wouldn't need to change at all.

10. **What's the biggest risk in this system?**
    Prompt injection via a crafted Slack message trying to manipulate task
    creation, and over-trusting a single static assignee map at scale —
    both are documented in `docs/security.md` with concrete mitigations
    and remaining limitations.

### Architecture questions

11. Why FastAPI over Flask/Django for this?
12. Why is the service stateless, and what would you change to run 3 replicas?
13. Walk me through the full request lifecycle from Slack message to Slack confirmation.
14. Why validate the AI's output with Pydantic even though the tool schema already constrains it?
15. How would you add a background queue instead of processing synchronously in the webhook handler?
16. What's the tradeoff of an in-memory idempotency cache vs. Redis?
17. How is configuration (secrets, defaults) separated from code?
18. Why does the router — not the AI or the adapters — decide which tool to call?
19. How would you support multiple Slack workspaces in one deployment?
20. What would you change if this needed to process thousands of messages per minute?

### AI/automation questions

21. How do you control hallucination risk in the assignee/date extraction?
22. What's your approach to prompt versioning as the system prompt evolves?
23. How would you evaluate extraction accuracy over time without manual review of every message?
24. Why include a `confidence` score in the schema, and how would you use it?
25. How is the AI prevented from acting on instructions embedded inside the Slack message itself?

### Security questions

26. Walk me through Slack's signature verification scheme and why the raw body matters.
27. How do you prevent replay attacks?
28. Where are secrets stored, and what would you change for a production secrets manager?
29. What data from Slack is sent to Anthropic, and what are the privacy implications?
30. What happens if someone posts a message trying to get the bot to leak its system prompt?

### Failure/scalability questions

31. What happens if Claude's API times out mid-request?
32. How would this system behave under a burst of 100 simultaneous Slack messages?
33. What's your rollback strategy if a bad deploy breaks task creation?
34. How would you add rate limiting per user/team to control cost and abuse?
35. How would you monitor cost (token usage) in production?

---

## Final GitHub Publishing Checklist

```text
[x] Requirements defined
[x] Architecture designed
[x] Repository structured
[x] Code implemented (webhook, AI extraction, 3 PM adapters, routing)
[x] Environment variables documented (.env.example)
[x] APIs integrated (Slack, Anthropic, Asana, Jira, ClickUp)
[x] AI integration completed (Claude tool calling + Pydantic validation)
[x] Error handling implemented (typed exceptions, retries, safe replies)
[x] Authentication implemented (Slack signature verification)
[x] Security reviewed (docs/security.md)
[x] Tests written (unit + integration, mocked externals)
[ ] Tests passed in a real environment with dependencies installed
[x] Documentation completed (README + docs/*)
[ ] Screenshots captured
[ ] Demo video recorded
[ ] Live demo deployed
[ ] Repository pushed to GitHub
[ ] Portfolio page created on sohaggain.com
[ ] Resume entry added
[ ] LinkedIn post published
[x] Interview preparation completed
```

Note: automated tests were syntax-validated and reviewed for correctness in
this environment, but could not be executed end-to-end here due to no
network/package-installation access. Run `pytest --cov=src` locally or in
CI (the included GitHub Actions workflow does this automatically) before
marking "Tests passed" complete.
