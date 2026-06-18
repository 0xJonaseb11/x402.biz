import logging
from decimal import Decimal
from typing import Any

from x402_biz.discovery.bazaar import BazaarClient
from x402_biz.discovery.ranking import select_top
from x402_biz.orchestrator.state import TaskState
from x402_biz.payments.buyer import get_buyer
from x402_biz.policy.spending import evaluate_spend

logger = logging.getLogger(__name__)

_bazaar: BazaarClient | None = None


def get_bazaar() -> BazaarClient:
    global _bazaar
    if _bazaar is None:
        _bazaar = BazaarClient()
    return _bazaar


def discover_node(state: TaskState) -> dict[str, Any]:
    intent = state.get("intent") or ""
    preferred = state.get("preferred_networks") or []
    budget = state.get("budget_usdc") or "0"

    try:
        candidates = get_bazaar().search(intent, preferred, budget)
    except Exception as exc:
        logger.exception("bazaar search failed intent=%s", intent)
        return {
            "status": "failed",
            "error": f"discovery failed: {exc}"[:500],
            "candidates": [],
        }

    if not candidates:
        from x402_biz.seller.enable import seller_enabled

        hint = ""
        if not seller_enabled():
            hint = (
                " (enable local seller: X402_PUBLIC_BASE_URL + X402_SELLER_EVM_PAY_TO)"
            )
        return {
            "status": "failed",
            "error": f"no matching x402 services found{hint}",
            "candidates": [],
        }

    return {
        "status": "negotiating",
        "candidates": [c.to_dict() for c in candidates],
    }


def negotiate_node(state: TaskState) -> dict[str, Any]:
    from x402_biz.models.discovery import ServiceCandidate

    raw = state.get("candidates") or []
    if not raw:
        return {"status": "failed", "error": "no candidates to negotiate"}

    candidates = [ServiceCandidate.model_validate(item) for item in raw]
    budget = Decimal(state.get("budget_usdc") or "0")
    preferred = state.get("preferred_networks") or []

    selected = select_top(candidates, budget, preferred)
    if selected is None:
        return {"status": "failed", "error": "no provider within budget"}

    if selected.price_usdc > budget:
        return {
            "status": "failed",
            "error": f"cheapest provider costs {selected.price_usdc} USDC, budget {budget}",
        }

    quote = {
        "provider": selected.provider,
        "url": selected.url,
        "price_usdc": f"{selected.price_usdc:.6f}",
        "network": selected.network,
        "scheme": selected.scheme,
        "rank_score": selected.rank_score,
    }

    return {
        "status": "authorizing",
        "selected_provider": selected.to_dict(),
        "quote": quote,
    }


def authorize_node(state: TaskState) -> dict[str, Any]:
    from x402_biz.db.repositories.payments import PaymentRepository

    quote = state.get("quote")
    if not quote:
        return {"status": "failed", "error": "missing quote for authorization"}

    amount = Decimal(quote["price_usdc"])
    budget = Decimal(state.get("budget_usdc") or "0")
    if amount > budget:
        return {"status": "failed", "error": f"quote {amount} exceeds task budget {budget}"}

    daily_spent = PaymentRepository().sum_settled_last_24h()
    from x402_biz.config import get_settings

    decision = evaluate_spend(amount, daily_spent, get_settings().spend_daily_cap_usdc)

    if not decision.allowed and not decision.needs_human:
        return {"status": "failed", "error": decision.reason or "spend denied"}

    if decision.needs_human and not state.get("spend_approved"):
        return {
            "status": "awaiting_approval",
            "spend_level": decision.level,
            "approval_required": decision.to_dict(),
        }

    return {"status": "procuring", "spend_level": decision.level}


def procure_node(state: TaskState) -> dict[str, Any]:
    provider = state.get("selected_provider")
    quote = state.get("quote")
    if not provider or not quote:
        return {"status": "failed", "error": "missing provider or quote for procurement"}

    url = provider.get("url") or quote.get("url")
    if not url:
        return {"status": "failed", "error": "provider url missing"}

    from x402_biz.payments.url import build_procurement_url, payment_failure_detail

    intent = state.get("intent") or ""
    url = build_procurement_url(url, intent)

    network = quote.get("network") or provider.get("network") or ""
    scheme = quote.get("scheme") or provider.get("scheme") or "exact"
    amount = quote.get("price_usdc") or str(provider.get("price_usdc") or "0")

    try:
        paid = get_buyer().pay_for_resource(url, method="GET", network=network, scheme=scheme)
    except Exception as exc:
        logger.exception("x402 payment failed url=%s", url)
        return {"status": "failed", "error": f"payment failed: {exc}"[:500]}

    if not paid.success:
        detail = payment_failure_detail(paid.settlement)
        return {
            "status": "failed",
            "error": f"payment unsuccessful status={paid.status_code}{detail}",
            "payment_receipt": paid.to_receipt(amount),
        }

    receipt = paid.to_receipt(amount)
    receipt["scheme"] = scheme

    return {
        "status": "executing",
        "payment_receipt": receipt,
        "task_output": paid.body,
    }


def execute_node(state: TaskState) -> dict[str, Any]:
    from x402_biz.execution.runner import get_execution_runner

    output = state.get("task_output")
    quote = state.get("quote")
    provider = state.get("selected_provider")
    task_id = state.get("task_id") or ""

    if not quote or not provider:
        return {"status": "failed", "error": "missing quote or provider for execution"}

    result = get_execution_runner().run(
        task_id=task_id,
        intent=state.get("intent") or "",
        output_body=output,
        quote=quote,
        provider=provider,
    )
    if not result.ok:
        return {"status": "failed", "error": result.error or "execution failed"}

    manifest = result.manifest.to_dict() if result.manifest else None
    return {
        "status": "verifying",
        "output_artifact_uri": result.artifact_uri,
        "execution_manifest": manifest,
        "task_output": output,
    }


def verify_node(state: TaskState) -> dict[str, Any]:
    from x402_biz.verification.validator import get_verification_validator

    manifest = state.get("execution_manifest")
    if not manifest:
        return {"status": "failed", "error": "missing execution manifest for verification"}

    provider = state.get("selected_provider") or {}
    report = get_verification_validator().validate(
        output_body=state.get("task_output"),
        manifest=manifest,
        payment_receipt=state.get("payment_receipt"),
        output_schema=provider.get("output_schema"),
    )
    report_dict = report.to_dict()
    if not report.passed:
        return {
            "status": "failed",
            "error": "verification failed",
            "verification_report": report_dict,
        }
    return {"status": "settling", "verification_report": report_dict}


def settle_node(state: TaskState) -> dict[str, Any]:
    """Finalize settlement.

    For the x402 `exact` scheme, settlement is atomic with procurement: the
    facilitator verifies and settles on-chain during `procure_node`, and the
    receipt (tx signature + settlement response) is already persisted via
    `task.payment_settled`. This node is the explicit settlement checkpoint in
    the lifecycle; it advances to reputation once payment is confirmed. Deferred
    schemes (`upto`, `batch-settlement`) would perform the actual settle call
    here instead.
    """
    return {"status": "reputation"}


def reputation_node(state: TaskState) -> dict[str, Any]:
    from decimal import Decimal

    from x402_biz.reputation.agent import get_reputation_agent

    provider = state.get("selected_provider") or {}
    quote = state.get("quote") or {}
    url = provider.get("url") or quote.get("url")
    if not url:
        return {"status": "completed"}

    verification = state.get("verification_report") or {}
    price = Decimal(quote.get("price_usdc") or provider.get("price_usdc") or "0")
    network = quote.get("network") or provider.get("network") or ""

    record = get_reputation_agent().record_outcome(
        provider_url=url,
        network=network,
        success=True,
        verification_passed=bool(verification.get("passed")),
        price_usdc=price,
    )
    return {"status": "completed", "reputation_report": record.to_dict()}


def record_failure_reputation(state: TaskState) -> dict[str, Any] | None:
    from decimal import Decimal

    from x402_biz.reputation.agent import get_reputation_agent

    provider = state.get("selected_provider") or {}
    quote = state.get("quote") or {}
    url = provider.get("url") or quote.get("url")
    if not url:
        return None

    verification = state.get("verification_report") or {}
    price = Decimal(quote.get("price_usdc") or provider.get("price_usdc") or "0")
    network = quote.get("network") or provider.get("network") or ""

    record = get_reputation_agent().record_outcome(
        provider_url=url,
        network=network,
        success=False,
        verification_passed=bool(verification.get("passed")),
        price_usdc=price,
    )
    return record.to_dict()


def fail_node(state: TaskState) -> dict[str, Any]:
    report = record_failure_reputation(state)
    result: dict[str, Any] = {
        "status": "failed",
        "error": state.get("error") or "orchestrator failure",
    }
    if report:
        result["reputation_report"] = report
    return result


def route_after_discover(state: TaskState) -> str:
    if state.get("status") == "failed":
        return "fail"
    return "negotiate"


def route_after_negotiate(state: TaskState) -> str:
    if state.get("status") == "failed":
        return "fail"
    return "authorize"


def route_after_authorize(state: TaskState) -> str:
    status = state.get("status")
    if status == "failed":
        return "fail"
    if status == "awaiting_approval":
        return "hold"
    return "procure"


def route_after_procure(state: TaskState) -> str:
    if state.get("status") == "failed":
        return "fail"
    return "execute"


def route_after_verify(state: TaskState) -> str:
    if state.get("status") == "failed":
        return "fail"
    return "settle"
