# X404-BIZ Backlog

Living checklist for backend completion before the local monitoring dashboard.
Update status as PRs merge. Goal: **Phase A done** before any frontend work.

Legend: `[ ]` todo · `[~]` in progress · `[x]` done

---

## Phase A — Prove the machine works (before dashboard)

| Status | ID | Branch | Deliverable |
|--------|-----|--------|-------------|
| [x] | A1 | `feat/phase-a` | `GET /v1/tasks` list with optional `?status=` and `?limit=` |
| [x] | A2 | `feat/phase-a` | Seller Bazaar extension includes `method: GET` (+ server extension) |
| [x] | A3 | `feat/phase-a` | Live testnet E2E script validates full lifecycle events |
| [x] | A4 | `feat/phase-a` | Manual run: funded wallets + gateway → task completes on testnet |
| [x] | A5 | `feat/phase-a` | E2E auto-saves JSON payment receipt (`receipts/`, tx hash + explorer link) |

**Exit:** One successful live testnet task end-to-end; task list API ready for UI. ✅

### A4 manual checklist

- [x] `.env` has `SUPABASE_*`, `EVM_PRIVATE_KEY`, `SVM_PRIVATE_KEY`
- [x] Gateway running: `uv run uvicorn x402biz.main:app --host 0.0.0.0 --port 8000`
- [x] Optional seller: `X402_PUBLIC_BASE_URL`, `X402_SELLER_*_PAY_TO`
- [x] Run: `uv run python scripts/e2e_testnet.py --network base-sepolia`
- [x] Task status `completed`, lifecycle events present, receipt JSON saved

---

## Phase B — Core agent gaps (AGENTS.md parity)

| Status | ID | Branch | Deliverable |
|--------|-----|--------|-------------|
| [x] | B1 | `feat/contracts` | Persist negotiated quotes to `contracts` table |
| [x] | B2 | `feat/discovery+` | Discovery fallbacks: Bazaar catalog, `/.well-known/x402`, `services` registry |
| [x] | B3 | `feat/refund` | Refund / compensating action on verification failure |
| [x] | B4 | `feat/refund` | Real artifact storage (Supabase Storage) + documented MVP fallback |
| [x] | B5 | `feat/refund` | Settlement: documented procure=settle for `exact` scheme |

**Exit:** Negotiation produces signed quotes; discovery resilient; failure paths compensated. ✅

### Phase B notes

- **B3 refunds:** `exact` settles on-chain at procurement (no escrow), so refunds are
  recorded as auditable **claims** — payment marked `refund_requested`, `task.refund_requested`
  event emitted, provider reputation penalized. Real reversal needs seller action.
- **B4 artifacts:** `ArtifactStore` abstraction. Set `ARTIFACT_BUCKET` to upload outputs to
  Supabase Storage (S3-compatible) and get a retrievable URL. Without it, a `NullArtifactStore`
  returns an opaque `artifact://` URI (MVP, content not persisted).
- **B5 settlement:** for `exact`, verify+settle is atomic with procurement; `settle_node` is the
  explicit lifecycle checkpoint. Deferred schemes (`upto`, `batch-settlement`) would settle there.

---

## Phase C — Gateway hardening (before public dashboard deploy)

| Status | ID | Branch | Deliverable |
|--------|-----|--------|-------------|
| [x] | C1 | `feat/gateway-hardening` | API key RBAC (admin/human/agent) on task + monitoring routes |
| [x] | C2 | `feat/gateway-hardening` | CORS for local Vite dev server |
| [x] | C3 | `feat/gateway-hardening` | `Idempotency-Key` on `POST /v1/tasks` |

**Exit:** Gateway safe to expose to a deployed static UI. ✅

### Phase C notes

- **C1 auth:** opt-in API keys via `GATEWAY_{ADMIN,HUMAN,AGENT}_API_KEYS` and `X-API-Key`
  header. No keys configured → open (dev mode), so local E2E/tests work unchanged. Agents
  create/read; humans approve/reject + monitoring; admin = all. `/health` + `/.well-known/*` public.
- **C2 cors:** `CORS_ALLOW_ORIGINS` (comma-separated); defaults to Vite ports (5173) in development.
- **C3 idempotency:** optional `Idempotency-Key` header on task creation dedupes the paid
  pipeline; repeats return the original task. Backed by `idempotency_keys` table (migration 02).

---

## Phase D — Monitoring dashboard (local first)

| Status | ID | Branch | Deliverable |
|--------|-----|--------|-------------|
| [ ] | D1 | `feat/dash-ui` | Vite + React app on localhost |
| [ ] | D2 | — | Overview: health, alert count, pending approvals |
| [ ] | D3 | — | Approvals inbox (approve / reject) |
| [ ] | D4 | — | Task list + detail + event timeline |
| [ ] | D5 | — | Monitoring alerts feed |
| [ ] | D6 | — | Deploy static site to Render (after Phase C) |

**Start only after Phase A exit criteria met.**

---

## Already shipped (main)

- [x] LangGraph pipeline (discover → reputation)
- [x] x402 buyer + seller + well-known manifests
- [x] Spending policy + approval inbox API
- [x] Reputation + monitoring agents
- [x] Supabase persistence + integration tests
- [x] Render Dockerfile + blueprint
- [x] GitHub Actions CI (pytest + ruff)
- [x] E2E lifecycle helpers + testnet script skeleton

---

## PR merge order (current sprint)

1. ~~`feat/phase-a`~~ — Phase A complete (merge to main)
2. ~~`feat/contracts`~~ — B1 on main via #17
3. ~~`feat/discovery+`~~ — B2 on main via #18
4. `feat/refund` — B3 refunds + B4 artifacts + B5 settlement docs
5. `feat/gateway-hardening` — C1 auth + C2 CORS + C3 idempotency
6. Phase D (dashboard)
