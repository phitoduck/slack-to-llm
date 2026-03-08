# Slack Export Utils

## Python / UV Conventions

- Never call `python` or `python3` directly — always use `uv run`
- Never use `uv pip install` — only `uv add` and `uv run`
- Test runner: `uv run pytest`

## Project Structure

- `src/slack_export/` — Python package for JSON→TOON conversion
- `sync.sh` — main sync script (archive → export → convert)
- `channels.yaml` — selective channel config
- `archive/` — raw slackdump data (gitignored)
- `export/` — JSON export intermediate (gitignored)
- `toon/` — TOON output for Claude (gitignored)

## Testing

```bash
# Unit tests (fast)
uv run pytest tests/unit/ -v

# E2E tests (requires slackdump auth + test channel)
uv run pytest tests/e2e/ -v -m slow

# All tests
uv run pytest -v
```
