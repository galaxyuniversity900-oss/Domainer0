import pytest
from fastapi.testclient import TestClient
from app.main import app

@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client

def test_health_is_paper_only(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["live_trading_enabled"] is False

def test_add_value_and_decision(client):
    name = "sentinel-test-portfolio-2026.example"
    r = client.post("/domains", json={"name": name, "asking_price_usd": 4.5})
    assert r.status_code in (200, 409)
    v = client.get(f"/domains/{name}/valuation")
    assert v.status_code == 200
    assert v.json()["confidence"] == "very_low"
    d = client.get(f"/domains/{name}/decision")
    assert d.status_code == 200
    assert d.json()["recommendation"] == "manual_research_only"
    assert d.json()["live_action_permitted"] is False

def test_live_actions_blocked(client):
    assert client.post("/live/buy").status_code == 403
    assert client.post("/live/transfer").status_code == 403

def test_demo_connector_is_labelled_synthetic(client):
    r = client.get("/connectors/demo/search", params={"q": "sample"})
    assert r.status_code == 200
    body = r.json()
    assert body["mode"] == "synthetic_demo"
    assert body["results"][0]["is_synthetic"] is True

def test_market_evidence_requires_provenance(client):
    bad = client.post("/evidence", json={
        "domain": "evidence-check.example", "marketplace": "test",
        "evidence_type": "completed_sale", "price": 1200, "is_synthetic": False
    })
    assert bad.status_code == 422
    good = client.post("/evidence", json={
        "domain": "evidence-check.example", "marketplace": "fixture",
        "evidence_type": "completed_sale", "price": 1200, "is_synthetic": True
    })
    assert good.status_code == 200
    assert good.json()["is_synthetic"] is True
    listed = client.get("/evidence/evidence-check.example")
    assert listed.status_code == 200
    assert len(listed.json()) >= 1
