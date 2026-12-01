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

def test_watchlist_and_manual_alert(client):
    name = "sentinel-watch-alert.example"
    added = client.post("/domains", json={"name": name, "asking_price_usd": 4.0})
    assert added.status_code in (200, 409)
    watched = client.post("/watchlist", json={
        "domain": name, "target_buy_price_usd": 5.0, "target_sell_price_usd": 50.0
    })
    assert watched.status_code in (200, 409)
    result = client.get("/alerts/evaluate")
    assert result.status_code == 200
    match = [x for x in result.json()["triggered"] if x["domain"] == name]
    assert match and match[0]["automated_purchase"] is False
    notifications = client.get("/notifications", params={"unread_only": True})
    assert notifications.status_code == 200
    own = [x for x in notifications.json() if x["notification_type"] == "buy_price_watch" and name in x["title"]]
    assert own
    marked = client.post(f"/notifications/{own[0]['id']}/read")
    assert marked.status_code == 200 and marked.json()["is_read"] is True

def test_agent_memory_is_persisted_and_audited(client):
    payload = {
        "memory_key": "market-data-policy-test", "category": "policy",
        "content": "Completed sales must retain source provenance.",
        "source_reference": "docs/IMPLEMENTATION_SPEC.md", "confidence": "supported"
    }
    saved = client.post("/agent/memory", json=payload)
    assert saved.status_code == 200
    listed = client.get("/agent/memory")
    assert listed.status_code == 200
    assert any(x["memory_key"] == payload["memory_key"] for x in listed.json())

def test_web_dashboard_is_served_same_origin(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "DOMAIN SENTINEL" in response.text
    assert client.get("/assets/styles.css").status_code == 200

def test_pwa_manifest_icon_and_service_worker(client):
    assert client.get("/assets/manifest.webmanifest").status_code == 200
    assert client.get("/assets/icon.svg").status_code == 200
    worker = client.get("/service-worker.js")
    assert worker.status_code == 200
    assert worker.headers.get("service-worker-allowed") == "/"

def test_godaddy_micro_units_are_normalized_without_network():
    from app.connectors.godaddy import parse_availability_response
    result = parse_availability_response({"availabilities": [{
        "domainName": "auction-example.com", "status": "AVAILABLE",
        "listing": {"currencyId": "USD", "listingType": "EXPIRY_AUCTIONS",
                    "priceCurrent": 50000000, "priceRenewal": 21990000,
                    "priceTransfer": 11990000}
    }]})
    assert len(result) == 1
    assert result[0].price == 50.0
    assert result[0].is_synthetic is False
    assert "Renewal USD=21.99" in result[0].evidence_note

def test_godaddy_connector_fails_closed_without_credentials(client):
    from app.config import settings
    if settings.godaddy_api_key:
        pytest.skip("GoDaddy API key configured in this environment")
    response = client.post("/connectors/godaddy/availability", json={"domains": ["example.com"]})
    assert response.status_code == 503

def test_afternic_prices_are_normalized_from_micro_units():
    from app.connectors.afternic import parse_portfolio_response
    result = parse_portfolio_response({"domains": [{
        "name": "portfolio-example.com", "buynowPrice": 500000000,
        "listStatus": "ACTIVE", "updatedAt": "2026-11-30T12:00:00Z"
    }]})
    assert len(result) == 1
    assert result[0].price == 500.0
    assert result[0].marketplace == "Afternic"
    assert result[0].is_synthetic is False

def test_afternic_connector_fails_closed_without_credentials(client):
    from app.config import settings
    if settings.afternic_api_key and settings.afternic_api_secret:
        pytest.skip("Afternic API credentials configured in this environment")
    response = client.post("/connectors/afternic/portfolio-sync")
    assert response.status_code == 503

def test_sedo_xml_parser_preserves_original_currency():
    from app.connectors.sedo import parse_domain_search_xml
    xml = '''<?xml version="1.0"?><SEDOSEARCH ver="1.0"><item>
      <domain>sample-euro.com</domain><type>D</type><price>99.99</price>
      <currency>0</currency><rank>1</rank><url>https://sedo.com/details</url>
    </item></SEDOSEARCH>'''
    result = parse_domain_search_xml(xml)
    assert len(result) == 1
    assert result[0].price == 99.99
    assert result[0].currency == "EUR"

def test_sedo_fault_xml_is_not_treated_as_listing():
    from app.connectors.sedo import parse_domain_search_xml
    import pytest
    with pytest.raises(ValueError):
        parse_domain_search_xml('<SEDOFAULT><faultstring>Bad credentials</faultstring></SEDOFAULT>')

def test_sedo_connector_fails_closed_without_credentials(client):
    from app.config import settings
    if settings.sedo_partner_id and settings.sedo_sign_key:
        pytest.skip("Sedo API credentials configured in this environment")
    response = client.post("/connectors/sedo/search", params={"q": "example"})
    assert response.status_code == 503

def test_marketplace_registry_reports_unconfigured_providers(client):
    response = client.get("/connectors")
    assert response.status_code == 200
    names = {item["name"] for item in response.json()["connectors"]}
    assert {"demo", "godaddy_auctions", "afternic", "sedo", "atom"}.issubset(names)
    assert all("configured" in item for item in response.json()["connectors"])


def test_agent_analysis_refuses_to_invent_completed_sale_value(client):
    name = "agent-no-sales-evidence.example"
    response = client.get(f"/agent/analyze/{name}")
    assert response.status_code == 200
    report = response.json()
    assert report["valuation"]["estimated_value_usd"] is None
    assert report["valuation"]["confidence"] == "very_low"
    assert report["strategy"]["buy_target_usd"] is None
    assert report["strategy"]["sell_target_usd"] is None
    assert report["live_actions_enabled"] is False


def test_agent_analysis_uses_only_verified_usd_completed_sales(client):
    name = "agent-completed-sale-evidence.example"
    evidence = client.post("/evidence", json={
        "domain": name, "marketplace": "test-market",
        "evidence_type": "completed_sale", "price": 120.0,
        "currency": "USD", "source_reference": "verified-fixture-001",
        "is_synthetic": False
    })
    assert evidence.status_code == 200
    report = client.get(f"/agent/analyze/{name}").json()
    assert report["valuation"]["estimated_value_usd"] == 120.0
    assert report["valuation"]["basis"] == "median_verified_usd_completed_sales_for_exact_domain"
    assert report["strategy"]["buy_target_usd"] == 5.0
    assert report["strategy"]["sell_target_usd"] == 180.0


def test_agent_forecast_requires_minimum_history(client):
    name = "agent-forecast-insufficient.example"
    response = client.get(f"/agent/forecast/{name}")
    assert response.status_code == 200
    assert response.json()["status"] == "insufficient_data"
    assert response.json()["forecast_usd"] is None


def test_agent_forecast_is_experimental_and_never_a_trade_instruction(client):
    from datetime import datetime, timedelta, timezone
    name = "agent-forecast-history.example"
    now = datetime.now(timezone.utc)
    for days_ago, price in [(30, 10.0), (15, 12.0), (0, 14.0)]:
        response = client.post("/evidence", json={
            "domain": name, "marketplace": "test-market",
            "evidence_type": "asking_price", "price": price, "currency": "USD",
            "source_reference": f"forecast-fixture-{days_ago}",
            "observed_at": (now - timedelta(days=days_ago)).isoformat(),
            "is_synthetic": False
        })
        assert response.status_code == 200
    report = client.get(f"/agent/forecast/{name}", params={"horizon_days": 30}).json()
    assert report["status"] == "experimental_linear_projection"
    assert report["direction"] == "up"
    assert report["confidence"] == "very_low"
    assert report["live_actions_enabled"] is False


def test_agent_forecast_rejects_out_of_range_horizon(client):
    name = "agent-forecast-horizon.example"
    assert client.get(f"/agent/forecast/{name}", params={"horizon_days": 365}).status_code == 422


def test_local_model_is_disabled_by_default(client):
    from app.config import settings
    if settings.local_llm_enabled:
        pytest.skip("Local model explicitly enabled in this environment")
    status = client.get("/agent/local-model/status")
    assert status.status_code == 200
    assert status.json()["enabled"] is False
    response = client.post("/agent/local-model/analyze/local-model-disabled.example")
    assert response.status_code == 503


def test_local_model_rejects_non_loopback_endpoint():
    from app.local_model import validate_local_ollama_url
    with pytest.raises(ValueError):
        validate_local_ollama_url("http://example.com:11434")
    with pytest.raises(ValueError):
        validate_local_ollama_url("https://127.0.0.1:11434")
    assert validate_local_ollama_url("http://127.0.0.1:11434") == "http://127.0.0.1:11434"


def test_local_model_adapter_validates_structured_output():
    import asyncio
    import httpx
    from app.local_model import generate_local_commentary

    def handler(request):
        return httpx.Response(200, json={"response": __import__("json").dumps({
            "summary": "Insufficient evidence for a reliable estimate.",
            "risks": ["No completed sales."],
            "missing_evidence": ["Verified comparables."],
            "manual_checks": ["Check renewal fees."],
            "recommendation": "research_only"
        })})

    analysis = {
        "domain": "local-model-test.example",
        "evidence": {"completed_sales_usd": 0},
        "valuation": {"estimated_value_usd": None},
        "strategy": {"recommendation": "research_only"},
        "warnings": ["No verified sales."]
    }
    result = asyncio.run(generate_local_commentary(
        base_url="http://127.0.0.1:11434", model="test-model",
        analysis=analysis, transport=httpx.MockTransport(handler)
    ))
    assert result["provider"] == "ollama_local"
    assert result["analysis"]["recommendation"] == "research_only"
    assert result["live_actions_enabled"] is False


def test_local_model_adapter_rejects_invalid_json():
    import asyncio
    import httpx
    from app.local_model import generate_local_commentary

    def handler(request):
        return httpx.Response(200, json={"response": "not-json"})

    analysis = {"domain": "bad-model-output.example", "evidence": {}, "valuation": {},
                "strategy": {}, "warnings": []}
    with pytest.raises(ValueError):
        asyncio.run(generate_local_commentary(
            base_url="http://localhost:11434", model="test-model",
            analysis=analysis, transport=httpx.MockTransport(handler)
        ))


def test_market_monitor_alerts_are_deduplicated_and_manual_only():
    from app.models import NotificationRecord
    from sqlmodel import Session, select
    from app.db import engine
    from scripts.market_monitor import _manual_alert
    domain = "monitor-alert-dedupe.example"
    direction = "market price at/below buy target"
    with Session(engine) as session:
        first = _manual_alert(session, domain, direction, 4.0, 5.0)
        session.commit()
        second = _manual_alert(session, domain, direction, 4.0, 5.0)
        session.commit()
        assert first is True
        assert second is False
        rows = session.exec(select(NotificationRecord).where(
            NotificationRecord.title == f"Marketplace threshold reached: {domain}"
        )).all()
        assert len(rows) == 1
        assert rows[0].notification_type == "market_price_watch"
        assert "manual-review" in rows[0].body


def test_market_monitor_exits_safely_when_disabled():
    import asyncio
    from app.config import settings
    from scripts.market_monitor import run
    if settings.market_monitor_enabled:
        pytest.skip("Monitor explicitly enabled in this environment")
    asyncio.run(run(60, once=True))


def test_empty_marketplace_secrets_are_normalized_to_none():
    from app.config import Settings
    config = Settings(_env_file=None, godaddy_api_key="", afternic_api_key=" ",
                      afternic_api_secret="", sedo_sign_key="", sedo_partner_id="")
    assert config.godaddy_api_key is None
    assert config.afternic_api_key is None
    assert config.afternic_api_secret is None
    assert config.sedo_sign_key is None
    assert config.sedo_partner_id is None


def test_market_monitor_alert_helper_initializes_and_deduplicates():
    from app.db import engine, init_db
    from app.models import NotificationRecord
    from scripts.market_monitor import _manual_alert
    from sqlmodel import Session, select
    init_db()
    domain = "monitor-alert-helper.example"
    with Session(engine) as session:
        assert _manual_alert(session, domain, "at/below buy target", 3.0, 5.0) is True
        session.commit()
        assert _manual_alert(session, domain, "at/below buy target", 3.0, 5.0) is False
        session.commit()
        rows = session.exec(select(NotificationRecord).where(
            NotificationRecord.title == f"Marketplace threshold reached: {domain}"
        )).all()
        assert len(rows) == 1
        assert rows[0].notification_type == "market_price_watch"
        assert rows[0].severity == "notice"
