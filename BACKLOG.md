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
- [x] Gateway running: `uv run uvicorn x404.main:app --host 0.0.0.0 --port 8000`
- [x] Optional seller: `X402_PUBLIC_BASE_URL`, `X402_SELLER_*_PAY_TO`
- [x] Run: `uv run python scripts/e2e_testnet.py --network base-sepolia`
- [x] Task status `completed`, lifecycle events present, receipt JSON saved

---

## Phase B — Core agent gaps (AGENTS.md parity)

| Status | ID | Branch | Deliverable |
|--------|-----|--------|-------------|
| [x] | B1 | `feat/contracts` | Persist negotiated quotes to `contracts` table |
| [x] | B2 | `feat/discovery+` | Discovery fallbacks: Bazaar catalog, `/.well-known/x402`, `services` registry |
| [ ] | B3 | `feat/refund` | Refund / compensating action on verification failure |
| [ ] | B4 | `feat/artifacts` | Real artifact storage (S3) or documented MVP decision |
| [ ] | B5 | `feat/settle` | Settlement agent: document procure=settle for `exact` or implement explicit settle step |

**Exit:** Negotiation produces signed quotes; discovery resilient; failure paths compensated.

---

## Phase C — Gateway hardening (before public dashboard deploy)

| Status | ID | Branch | Deliverable |
|--------|-----|--------|-------------|
| [ ] | C1 | `feat/auth` | API key or simple RBAC for human vs agent routes |
| [ ] | C2 | `feat/cors` | CORS for local Vite dev server |
| [ ] | C3 | `feat/idempotency` | `Idempotency-Key` on spend/settle POSTs |

**Exit:** Gateway safe to expose to a deployed static UI.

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
3. `feat/discovery+` — B2 discovery fallbacks
4. Phase B remaining (B3–B5)
4. Phase C then Phase D
