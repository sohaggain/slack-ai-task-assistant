import os

# Ensure a predictable, isolated environment for all tests, regardless of
# what a developer might have in their local .env file.
os.environ.setdefault("APP_ENV", "development")
os.environ.setdefault("SLACK_SIGNING_SECRET", "test-signing-secret")
os.environ.setdefault("SLACK_BOT_TOKEN", "xoxb-test-token")
os.environ.setdefault("ANTHROPIC_API_KEY", "test-anthropic-key")
os.environ.setdefault("ASANA_ACCESS_TOKEN", "test-asana-token")
os.environ.setdefault("ASANA_DEFAULT_PROJECT_GID", "12345")
os.environ.setdefault("ASANA_DEFAULT_WORKSPACE_GID", "67890")
