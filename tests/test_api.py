from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_is_paper_only():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["live_trading_enabled"] is False

def test_add_and_value_domain():
    r = client.post("/domains", json={"name":"example.com","asking_price_usd":5})
    assert r.status_code in (200, 409)
    v = client.get("/domains/example.com/valuation")
    assert v.status_code == 200
    assert v.json()["confidence"] == "very_low"

def test_live_actions_blocked():
    assert client.post("/live/buy").status_code == 403

def test_demo_connector_is_labelled_synthetic():
    r = client.get("/connectors/demo/search", params={"q":"sample"})
    assert r.status_code == 200
    body = r.json()
    assert body["mode"] == "synthetic_demo"
    assert body["results"][0]["is_synthetic"] is True
