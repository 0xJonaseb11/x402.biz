from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from x402_biz.config import get_settings
from x402_biz.models.reputation import ReputationRecord
from x402_biz.payments.models import PaidResourceResult
from x402_biz.seller.server import reset_resource_server


@pytest.fixture(autouse=True)
def unit_test_supabase(request, monkeypatch):
    """Unit tests must not require live Supabase credentials (CI has no .env)."""
    if request.node.get_closest_marker("integration") or request.node.get_closest_marker(
        "e2e_live"
    ):
        yield
        return

    from x402_biz.db import client as db_client

    monkeypatch.setenv("SUPABASE_URL", "https://test.supabase.co")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "test-service-role-key")
    get_settings.cache_clear()
    if hasattr(db_client.get_supabase, "cache_clear"):
        db_client.get_supabase.cache_clear()
    mock_client = MagicMock(name="supabase_client")
    monkeypatch.setattr(db_client, "create_client", lambda *_a, **_k: mock_client)
    yield
    get_settings.cache_clear()
    if hasattr(db_client.get_supabase, "cache_clear"):
        db_client.get_supabase.cache_clear()


@pytest.fixture
def seller_disabled(monkeypatch):
    monkeypatch.setenv("X402_PUBLIC_BASE_URL", "")
    monkeypatch.setenv("X402_SELLER_EVM_PAY_TO", "")
    monkeypatch.setenv("X402_SELLER_SVM_PAY_TO", "")
    get_settings.cache_clear()
    reset_resource_server()
    yield
    get_settings.cache_clear()
    reset_resource_server()


@pytest.fixture
def seller_env(monkeypatch):
    monkeypatch.setenv(
        "X402_SELLER_EVM_PAY_TO",
        "0x1234567890123456789012345678901234567890",
    )
    monkeypatch.setenv("X402_PUBLIC_BASE_URL", "https://api.example.com")
    get_settings.cache_clear()
    reset_resource_server()
    yield
    get_settings.cache_clear()
    reset_resource_server()


@pytest.fixture
def mock_monitoring(monkeypatch):
    from x402_biz.models.monitoring import MonitoringReport

    agent = MagicMock()
    agent.analyze_task.return_value = MonitoringReport(task_id="", alerts=[])
    monkeypatch.setattr("x402_biz.monitoring.agent.get_monitoring_agent", lambda: agent)
    return agent


@pytest.fixture
def zero_daily_spend(monkeypatch):
    monkeypatch.setattr(
        "x402_biz.db.repositories.payments.PaymentRepository.sum_settled_last_24h",
        lambda self: Decimal("0"),
    )


@pytest.fixture
def mock_reputation(monkeypatch):
    agent = MagicMock()
    agent.record_outcome.return_value = ReputationRecord(
        provider="https://example.com/deep-research",
        score=100.0,
        sample_size=1,
        networks=["solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64"],
    )
    agent.blend_score.side_effect = lambda _url, catalog_score: catalog_score
    monkeypatch.setattr("x402_biz.reputation.agent.get_reputation_agent", lambda: agent)
    return agent


@pytest.fixture
def mock_buyer(monkeypatch):
    buyer = MagicMock()
    buyer.pay_for_resource.return_value = PaidResourceResult(
        url="https://example.com/deep-research",
        status_code=200,
        network="solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64",
        scheme="exact",
        body='{"ok":true}',
        success=True,
        tx_signature="tx123",
        settlement={
            "success": True,
            "transaction": "tx123",
            "network": "solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64",
        },
    )
    monkeypatch.setattr("x402_biz.orchestrator.nodes.get_buyer", lambda: buyer)
    return buyer
