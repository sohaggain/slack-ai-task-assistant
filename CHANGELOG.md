# Changelog

All notable changes to this project are documented here.
This project follows [Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-08-06

### Added
- Slack Events API webhook with signature verification and replay protection.
- Claude-based intent extraction (forced tool use / structured output) for
  turning natural-language Slack messages into task-creation requests.
- Adapter pattern integrations for Asana, Jira, and ClickUp.
- Idempotent event handling (in-memory) to safely absorb Slack webhook retries.
- Structured JSON logging via structlog.
- Unit and integration test suite (pytest, respx-mocked HTTP).
- Docker image and docker-compose setup.
- GitHub Actions CI pipeline (lint, type-check, test, Docker build).
- Full documentation set (architecture, API, setup, security, testing,
  troubleshooting).

### Status
Maturity: **MVP / Development** — implemented and unit/integration tested
locally with mocked external APIs. Not yet deployed to a live environment.
