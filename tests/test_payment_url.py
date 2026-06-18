from x402_biz.payments.url import build_procurement_url, payment_failure_detail


def test_build_procurement_url_adds_query():
    url = build_procurement_url(
        "http://127.0.0.1:8000/v1/seller/research",
        "research solana defi trends",
    )
    assert "query=research" in url


def test_build_procurement_url_preserves_existing_query():
    url = "http://127.0.0.1:8000/v1/seller/research?query=existing"
    assert build_procurement_url(url, "ignored") == url


def test_payment_failure_detail():
    detail = payment_failure_detail(
        {"error_reason": "invalid_exact_evm_transaction_failed", "payer": "0xabc"}
    )
    assert "invalid_exact_evm_transaction_failed" in detail
    assert "0xabc" in detail
