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

Tasks: `POST /v1/tasks`, `GET /v1/tasks/{task_id}`, `GET /v1/tasks/{task_id}/events`

Approval (when status is `awaiting_approval`):

- `POST /v1/tasks/{task_id}/approve`
- `POST /v1/tasks/{task_id}/reject` with optional `{"reason": "..."}`

## Spending policy

Configure in `.env`:

| Variable | Default | Purpose |
|----------|---------|---------|
| `SPEND_LEVEL2_AUTO_APPROVE` | `true` | Auto-approve level 2 spends (10 to 100 USDC) |
| `SPEND_DAILY_CAP_USDC` | `1000` | Rolling 24h wallet spend cap |

Spend levels: under 10 USDC auto, 10 to 100 policy, over 100 requires human approval via the endpoints above.

## Layout

```
src/x404/           application code
supabase/migrations database schema
```
