# X404-BIZ

Agent Commerce Network: autonomous agents that discover services, pay via x402, execute work, and settle on EVM or Solana.

## Stack

- Python 3.13, FastAPI, LangGraph
- Supabase (Postgres)
- x402 payments (CDP facilitator)

## Setup

```bash
uv sync
cp .env.example .env
```

Set in `.env`:

- `SUPABASE_URL` (see `.env.example`)
- `SUPABASE_SERVICE_ROLE_KEY` from Supabase Dashboard → Project Settings → API → `service_role` secret

Project ref: `jctfgwrqcwlezgvqywug`

Apply database schema:

```bash
# Supabase CLI
supabase db push

# Or run SQL from supabase/migrations/ against your project
```

## Run

```bash
uv run uvicorn x404.main:app --host 0.0.0.0 --port 8000 --reload
```

Health: `GET /health`

Tasks: `POST /v1/tasks`, `GET /v1/tasks/{task_id}`

## Layout

```
src/x404/           application code
supabase/migrations database schema
```
