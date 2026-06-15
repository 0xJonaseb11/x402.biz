import logging
from decimal import Decimal
from typing import Any

from x404.discovery.bazaar import BazaarClient
from x404.discovery.ranking import select_top
from x404.orchestrator.state import TaskState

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
        return {
            "status": "failed",
            "error": "no matching x402 services found",
            "candidates": [],
        }

    return {
        "status": "negotiating",
        "candidates": [c.to_dict() for c in candidates],
    }


def negotiate_node(state: TaskState) -> dict[str, Any]:
    from x404.models.discovery import ServiceCandidate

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
        "status": "procuring",
        "selected_provider": selected.to_dict(),
        "quote": quote,
    }


def procure_node(state: TaskState) -> dict[str, Any]:
    return {"status": "executing"}


def execute_node(state: TaskState) -> dict[str, Any]:
    return {"status": "verifying"}


def verify_node(state: TaskState) -> dict[str, Any]:
    return {"status": "settling", "verification_report": {"passed": True, "checks": []}}


def settle_node(state: TaskState) -> dict[str, Any]:
    return {"status": "completed"}


def fail_node(state: TaskState) -> dict[str, Any]:
    return {"status": "failed", "error": state.get("error") or "orchestrator failure"}


def route_after_discover(state: TaskState) -> str:
    if state.get("status") == "failed":
        return "fail"
    return "negotiate"


def route_after_negotiate(state: TaskState) -> str:
    if state.get("status") == "failed":
        return "fail"
    return "procure"
