from unittest.mock import MagicMock

from x402_biz.orchestrator import nodes
from x402_biz.payments.models import PaidResourceResult


def test_procure_node_success(monkeypatch, zero_daily_spend):
    buyer = MagicMock()
    buyer.pay_for_resource.return_value = PaidResourceResult(
        url="https://example.com/api",
        status_code=200,
        network="eip155:84532",
        scheme="exact",
        body="result-data",
        success=True,
        tx_signature="0xabc",
        settlement={"success": True, "transaction": "0xabc", "network": "eip155:84532"},
    )
    monkeypatch.setattr(nodes, "get_buyer", lambda: buyer)

    state = {
        "task_id": "task-1",
        "selected_provider": {"url": "https://example.com/api", "network": "eip155:84532"},
        "quote": {
            "url": "https://example.com/api",
            "network": "eip155:84532",
            "scheme": "exact",
            "price_usdc": "0.010000",
        },
    }
    result = nodes.procure_node(state)
    assert result["status"] == "executing"
    assert result["payment_receipt"]["tx_signature"] == "0xabc"
    assert result["task_output"] == "result-data"


def test_procure_node_payment_failure(monkeypatch):
    buyer = MagicMock()
    buyer.pay_for_resource.side_effect = RuntimeError("wallet not funded")
    monkeypatch.setattr(nodes, "get_buyer", lambda: buyer)

    state = {
        "selected_provider": {"url": "https://example.com/api"},
        "quote": {"url": "https://example.com/api", "network": "eip155:84532", "price_usdc": "1"},
    }
    result = nodes.procure_node(state)
    assert result["status"] == "failed"
    assert "payment failed" in result["error"]
