# Copilot instructions

## Build / test / lint
- Sync/install dependencies:
  - `uv sync`
- Run the program:
  - `uv run python main.py`
- Add or update dependencies:
  - `uv add "<package>"`
  - `uv sync` (updates the environment; `uv.lock` will change when deps change)

## High-level architecture
- This repo is a **script-first** uv project.
- Entry point is `main.py` (run via `uv run python main.py`).
- `main.py` resolves configuration in this order for each setting:
  1) a local variable (initially `None`)
  2) an environment variable
  3) otherwise raises `RuntimeError`
- Required environment variables:
  - `OPENAI_BASE_URL`: OpenAI-compatible base URL (include the `/v1` prefix if your server expects it)
  - `OPENAI_API_KEY`
  - `OPENAI_MODEL`
- Dependency `pydantic-ai-slim[openai]` brings in the OpenAI Python SDK and pydantic-ai for future test harness code.

## Key conventions (repo-specific)
- Keep imports at the top of `main.py` (no lazy imports).
- Use **only** `OPENAI_BASE_URL` for the endpoint (no alternate env var names).
- Treat `.venv/` as local-only; don’t edit or rely on files under it.
- Avoid editing `uv.lock` by hand; change deps via `uv add` and let uv regenerate the lockfile.
