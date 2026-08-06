# Contributing

This is primarily a portfolio/reference project, but it is structured so it
can be extended and contributed to like any production codebase.

## Development setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env   # fill in real credentials
```

## Before opening a PR

```bash
ruff check src tests
mypy src --ignore-missing-imports
pytest --cov=src
```

## Adding a new PM tool integration

1. Create `src/integrations/<tool>_adapter.py` implementing `BasePMAdapter`.
2. Register it in the `_adapters` dict in `src/main.py`.
3. Add its credentials to `src/config.py` and `.env.example`.
4. Add unit tests under `tests/unit/test_<tool>_adapter.py` following the
   pattern in `test_asana_adapter.py`.

## Commit style

Use clear, imperative commit messages (`Add ClickUp adapter`, `Fix Slack
signature timestamp check`), and keep PRs focused on a single change.
