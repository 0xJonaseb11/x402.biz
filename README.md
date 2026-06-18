# 402-BIZ

Autonomous agent commerce: discover x402 services, pay on testnet, execute, verify, settle.

Python 3.13 · FastAPI · LangGraph · Supabase · x402 (EVM + Solana)

## Setup

```bash
uv sync
cp .env.example .env
```

Required in `.env`:

| Variable | Purpose |
|----------|---------|
| `SUPABASE_URL` | Postgres project URL |
| `SUPABASE_SERVICE_ROLE_KEY` | Service role key (Dashboard → API) |
| `EVM_PRIVATE_KEY` | Base Sepolia buyer wallet |
| `SVM_PRIVATE_KEY` | Solana Devnet buyer wallet (optional if EVM-only) |
| `ARTIFACT_BUCKET` | Supabase Storage bucket for execution outputs (optional; falls back to opaque `artifact://` URIs) |

Apply schema:

```bash
supabase db push
# or run migrations in supabase/migrations/ manually (01_initial_schema.sql, 02_idempotency.sql)
```

## Networks (testnet only)

Discovery and payments use **testnet** networks only. Mainnet providers are skipped.

| Network | CAIP-2 ID |
|---------|-----------|
| Base Sepolia (default EVM) | `eip155:84532` |
| Solana Devnet | `solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64` |

New tasks default to both unless you pass `preferred_networks` in the API body.

Fund **Base Sepolia USDC** on the buyer wallet (`EVM_PRIVATE_KEY` address) before E2E:

1. Derive address: `cast wallet address --private-key $EVM_PRIVATE_KEY` (or check MetaMask)
2. Request USDC at [Circle Base Sepolia faucet](https://faucet.circle.com/) — select **Base Sepolia**, not mainnet
3. Confirm on [Base Sepolia explorer](https://sepolia.basescan.org/) — token `0x036CbD...` (USDC)

The x402 paywall may show a wallet balance from another network; only Base Sepolia USDC counts for `--network base-sepolia`.

Facilitator default: `https://x402.org/facilitator`.

If E2E fails with `invalid_exact_evm_transaction_failed` but `scripts/check_testnet_wallet.py` shows USDC, the public x402.org relayer cannot settle. In **development**, local seller auto-uses an in-process relayer when `EVM_PRIVATE_KEY` is set. Force it explicitly:

```env
X402_LOCAL_FACILITATOR=true
```

## Run gateway

```bash
uv run uvicorn x402_biz.main:app --host 0.0.0.0 --port 8000 --reload
```

- Health: `GET /health`
- Create task: `POST /v1/tasks` — body: `intent`, `budget_usdc`, optional `preferred_networks`
- Poll: `GET /v1/tasks/{id}`, events: `GET /v1/tasks/{id}/events`
- Approvals: `GET /v1/tasks/approvals`, `POST /v1/tasks/{id}/approve|reject`

### Auth (optional)

Set `GATEWAY_{ADMIN,HUMAN,AGENT}_API_KEYS` (comma-separated) to enforce RBAC; send the key in
the `X-API-Key` header. With no keys set, the gateway runs open (dev mode). Roles: `agent`
creates/reads, `human` approves/rejects + monitoring, `admin` all. `/health` and `/.well-known/*`
stay public.

Pass `Idempotency-Key` on `POST /v1/tasks` to safely retry without starting a duplicate paid run.

## Live E2E (Phase A)

Terminal 1 — gateway (see above).

Terminal 2 — run the lifecycle script:

```bash
# Both testnets (default)
uv run python scripts/e2e_testnet.py

# Base Sepolia only
uv run python scripts/e2e_testnet.py --network base-sepolia

# Solana Devnet only
uv run python scripts/e2e_testnet.py --network solana-devnet

# Custom base URL / intent / timeout
uv run python scripts/e2e_testnet.py \
  --base-url http://127.0.0.1:8000 \
  --intent "research solana defi trends" \
  --budget 5 \
  --timeout 120
```

**Pass criteria:** task status `completed` and full lifecycle events printed. On success, a JSON receipt is saved to `receipts/` (tx hash, network, amount, explorer link, full payment payload). Use `--receipt-dir` or `--no-receipt` to customize.

If Bazaar has no testnet provider for your intent, enable the built-in seller:

```env
X402_PUBLIC_BASE_URL=http://127.0.0.1:8000
X402_SELLER_EVM_PAY_TO=<your-base-sepolia-address>
X402_SELLER_SVM_PAY_TO=<your-solana-devnet-pubkey>   # optional
```

Restart the gateway after changing seller env vars.

## Tests

```bash
uv run pytest -q -m "not integration and not e2e_live"
uv run ruff check .
```

Integration tests (needs Supabase): `uv run pytest -m integration`

## Deploy (Render)

Blueprint + Dockerfile in repo. Set `SUPABASE_*`, wallet keys, and `X402_PUBLIC_BASE_URL` in the Dashboard. Health check: `GET /health`.

## Layout

```
src/x402_biz/           application code
scripts/            e2e_testnet.py
supabase/migrations database schema
BACKLOG.md          phase checklist (A–D)
```
