from unittest.mock import MagicMock
from uuid import UUID

from x402_biz.orchestrator.runner import TaskRunner
from x402_biz.payments.refund import (
    REASON_VERIFICATION_FAILED,
    build_refund_claim,
    evaluate_refund,
)


def _settled_payment() -> dict:
    return {
        "success": True,
        "tx_signature": "0xtxabc",
        "amount_usdc": "5.000000",
        "network": "eip155:84532",
        "scheme": "exact",
        "url": "https://example.com/api",
    }


def test_evaluate_refund_on_verification_failure():
    decision = evaluate_refund(
        {
            "payment_receipt": _settled_payment(),
            "verification_report": {"passed": False},
        }
    )
    assert decision.refund is True
    assert decision.reason == REASON_VERIFICATION_FAILED


def test_no_refund_when_verification_passes():
    decision = evaluate_refund(
        {
            "payment_receipt": _settled_payment(),
            "verification_report": {"passed": True},
        }
    )
    assert decision.refund is False


def test_no_refund_without_successful_payment():
    payment = _settled_payment()
    payment["success"] = False
    decision = evaluate_refund(
        {
            "payment_receipt": payment,
            "verification_report": {"passed": False},
        }
    )
    assert decision.refund is False


def test_no_refund_without_tx_signature():
    payment = _settled_payment()
    payment["tx_signature"] = None
    decision = evaluate_refund(
        {
            "payment_receipt": payment,
            "verification_report": {"passed": False},
        }
    )
    assert decision.refund is False


def test_build_refund_claim():
    claim = build_refund_claim(
        "00000000-0000-0000-0000-000000000001",
        _settled_payment(),
        REASON_VERIFICATION_FAILED,
    )
    assert claim["status"] == "requested"
    assert claim["original_tx"] == "0xtxabc"
    assert claim["amount_usdc"] == "5.000000"
    assert claim["reason"] == REASON_VERIFICATION_FAILED


def test_runner_requests_refund_on_verification_failure():
    repo = MagicMock()
    payments = MagicMock()
    contracts = MagicMock()
    payments.mark_refund_requested.return_value = {"id": "pay-1"}
    task_id = UUID("00000000-0000-0000-0000-000000000002")

    runner = TaskRunner(repo=repo, payments=payments, contracts=contracts)
    runner._handle_refund(
        task_id,
        {
            "status": "failed",
            "payment_receipt": _settled_payment(),
            "verification_report": {"passed": False},
        },
    )

    payments.mark_refund_requested.assert_called_once_with(
        task_id, REASON_VERIFICATION_FAILED
    )
    event_call = repo.append_event.call_args
    assert event_call.args[1] == "task.refund_requested"
    assert event_call.args[2]["reason"] == REASON_VERIFICATION_FAILED


def test_runner_skips_refund_when_no_settled_payment():
    repo = MagicMock()
    payments = MagicMock()
    payments.mark_refund_requested.return_value = None
    task_id = UUID("00000000-0000-0000-0000-000000000003")

    runner = TaskRunner(repo=repo, payments=payments, contracts=MagicMock())
    runner._handle_refund(
        task_id,
        {
            "status": "failed",
            "payment_receipt": {"success": False},
            "verification_report": {"passed": False},
        },
    )

    payments.mark_refund_requested.assert_not_called()
    repo.append_event.assert_not_called()
