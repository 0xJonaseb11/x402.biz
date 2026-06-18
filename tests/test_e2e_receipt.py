from x402_biz.e2e.receipt import (
    build_task_receipt,
    explorer_url,
    receipt_filename,
    save_task_receipt,
)


def test_build_task_receipt_includes_tx_and_explorer():
    task = {
        "id": "0a4bbd5f-4d81-4234-966d-6591bc9c3e60",
        "status": "completed",
        "intent": "research solana defi trends",
        "payment_receipt": {
            "url": "http://127.0.0.1:8000/v1/seller/research",
            "network": "eip155:84532",
            "scheme": "exact",
            "amount_usdc": "0.010000",
            "success": True,
            "tx_signature": "0xabc123",
            "settlement": {"success": True, "transaction": "0xabc123", "payer": "0xpayer"},
        },
        "quote": {"price_usdc": "0.010000", "provider": "X404 Research Agent"},
        "selected_provider": {"url": "http://127.0.0.1:8000/v1/seller/research"},
        "verification_report": {"passed": True},
    }
    receipt = build_task_receipt(task)
    assert receipt["tx_hash"] == "0xabc123"
    assert receipt["explorer_url"] == "https://sepolia.basescan.org/tx/0xabc123"
    assert receipt["verification_passed"] is True


def test_receipt_filename():
    name = receipt_filename("task-uuid", "eip155:84532")
    assert name == "task-uuid-eip155-84532-receipt.json"


def test_save_task_receipt(tmp_path):
    task = {
        "id": "task-1",
        "status": "completed",
        "intent": "test",
        "payment_receipt": {
            "network": "eip155:84532",
            "tx_signature": "0x1",
            "amount_usdc": "0.01",
            "success": True,
        },
    }
    path = save_task_receipt(task, tmp_path)
    assert path.exists()
    assert path.name == "task-1-eip155-84532-receipt.json"


def test_explorer_url_unknown_network():
    assert explorer_url("eip155:1", "0xabc") is None
