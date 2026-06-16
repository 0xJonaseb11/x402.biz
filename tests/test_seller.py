import pytest
from fastapi.testclient import TestClient

from x404.config import get_settings
from x404.main import create_app
from x404.seller.routes_config import build_seller_routes
from x404.seller.server import reset_resource_server
from x404.seller.service import run_research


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


def test_run_research():
    result = run_research("solana defi")
    assert result["query"] == "solana defi"
    assert "summary" in result
    assert result["sources"] == []


def test_run_research_rejects_empty():
    with pytest.raises(ValueError, match="query is required"):
        run_research("   ")


def test_seller_routes_when_enabled(seller_env):
    routes = build_seller_routes()
    config = routes["GET /v1/seller/research"]
    assert config.resource == "https://api.example.com/v1/seller/research"
    assert len(config.accepts) == 1
    assert config.extensions is not None
    assert "bazaar" in config.extensions


def test_seller_route_hidden_when_disabled():
    get_settings.cache_clear()
    client = TestClient(create_app())
    response = client.get("/v1/seller/research", params={"query": "test"})
    assert response.status_code == 404


def test_health_shows_seller_enabled(seller_env):
    client = TestClient(create_app())
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["seller_enabled"] is True
