# Stock Score API (MVP)

FastAPI backend exposing v1 endpoints: search, snapshot, peers, macro.

- Python 3.10+
- Uvicorn for local runs

## Run (uv)

Prereqs: Python 3.10+ and uv installed.

1) Create venv and install deps
- uv venv
- uv pip install -r requirements.txt

2) Run server on :8000
- uv run uvicorn app.main:app --reload --port 8000

Note: `pyproject.toml` uses [project] (PEP 621) so `uv run` works without Poetry. Requirements are pinned in `requirements.txt` for reproducible installs.

## Endpoints
- GET /healthz
- GET /v1/tickers/search?q=
- GET /v1/tickers/{ticker}/snapshot
- GET /v1/macro/snapshot

Schemas align with docs DTO v1.
