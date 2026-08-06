# Setup Guide

## Prerequisites

- Python 3.12+
- A Slack workspace where you can install a custom app
- An Anthropic API key (https://console.anthropic.com)
- At least one of: Asana personal access token, Jira Cloud API token,
  ClickUp API token
- (Optional) Docker + Docker Compose for containerized runs
- (Optional) `ngrok` or similar for exposing localhost during local Slack testing

## 1. Clone and install

```bash
git clone <YOUR_GITHUB_URL>/slack-ai-task-assistant.git
cd slack-ai-task-assistant
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## 2. Create the Slack app

1. Go to https://api.slack.com/apps → **Create New App** → From scratch.
2. Under **OAuth & Permissions**, add bot token scopes:
   - `chat:write`
   - `channels:history` (and `groups:history` if you need private channels)
3. Install the app to your workspace and copy the **Bot User OAuth Token**
   (`xoxb-...`) into `SLACK_BOT_TOKEN`.
4. Under **Basic Information**, copy the **Signing Secret** into
   `SLACK_SIGNING_SECRET`.
5. Under **Event Subscriptions**:
   - Enable events.
   - Request URL: `https://<your-public-url>/slack/events` (Slack will call
     this immediately to verify — the app must already be running).
   - Subscribe to bot event: `message.channels` (add `message.groups` for
     private channels).
6. Invite the bot to the channel(s) you want it to listen in:
   `/invite @your-bot-name`.

## 3. Configure environment variables

```bash
cp .env.example .env
```

Fill in at minimum:

```
SLACK_SIGNING_SECRET=...
SLACK_BOT_TOKEN=xoxb-...
ANTHROPIC_API_KEY=sk-ant-...
DEFAULT_PM_TOOL=asana
ASANA_ACCESS_TOKEN=...
ASANA_DEFAULT_PROJECT_GID=...
ASANA_DEFAULT_WORKSPACE_GID=...
```

See `docs/api.md` and the comments in `.env.example` for the full list.

## 4. Run locally

```bash
bash scripts/run_local.sh
# or directly:
uvicorn src.main:app --reload --port 8000
```

Expose it publicly for Slack to reach it (during development):

```bash
ngrok http 8000
```

Use the `https://xxxx.ngrok.io/slack/events` URL as your Slack Event
Subscriptions Request URL.

## 5. Run with Docker

```bash
docker compose -f docker/docker-compose.yml up --build
```

## 6. Verify

```bash
curl http://localhost:8000/health
```

Then, in Slack, post in a channel the bot has joined:

```
Create a task for Sohag to review this document tomorrow.
```

You should see a ✅ confirmation reply within a few seconds.
