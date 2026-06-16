from fastapi.testclient import TestClient

from x404.config import get_settings
from x404.main import create_app
from x404.seller.server import reset_resource_server


def test_well_known_empty_when_seller_disabled():
    get_settings.cache_clear()
    reset_resource_server()
    client = TestClient(create_app())

    x402 = client.get("/.well-known/x402")
    assert x402.status_code == 200
    assert x402.json() == {"version": 2, "resources": []}

    card = client.get("/.well-known/agent-card.json")
    assert card.status_code == 200
    assert card.json()["name"] == "X404 Research Agent"
    assert card.json()["payment"]["networks"] == []


def test_well_known_lists_resources_when_seller_enabled(seller_env):
    client = TestClient(create_app())

    x402 = client.get("/.well-known/x402")
    assert x402.status_code == 200
    body = x402.json()
    assert body["version"] == 2
    assert len(body["resources"]) == 1
    assert body["resources"][0]["url"] == "https://api.example.com/v1/seller/research"
    assert body["resources"][0]["network"] == "eip155:84532"

    card = client.get("/.well-known/agent-card.json")
    assert card.status_code == 200
    assert card.json()["url"] == "https://api.example.com"
    assert "eip155:84532" in card.json()["payment"]["networks"]
