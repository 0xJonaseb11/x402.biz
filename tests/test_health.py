from fastapi.testclient import TestClient

from x402_biz.main import create_app


def test_health(seller_disabled):
    client = TestClient(create_app())
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["seller_enabled"] is False
