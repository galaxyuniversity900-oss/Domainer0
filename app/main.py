from contextlib import asynccontextmanager
from pathlib import Path
from datetime import datetime, timezone
from typing import Literal
from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlmodel import Session, select
from app.config import settings
from app.valuation import normalize_domain, baseline_valuation
from app.decision import evaluate_domain
from app.db import init_db, session_scope
from app.models import DomainRecord, AuditEvent, MarketEvidence, WatchlistRecord, AgentMemory, NotificationRecord
from app.connectors.registry import available_connectors
from app.agent import analyze_domain, forecast_domain_price
from app.local_model import generate_local_commentary

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(title=settings.app_name, version="0.4.0",
    description="Paper-only domain intelligence API. Live transactions are disabled.",
    lifespan=lifespan)

WEB_DIR = Path(__file__).resolve().parent.parent / "web"
if WEB_DIR.exists():
    app.mount("/assets", StaticFiles(directory=WEB_DIR), name="assets")

@app.get("/", include_in_schema=False)
def web_dashboard():
    index = WEB_DIR / "index.html"
    if not index.exists():
        raise HTTPException(404, "Web dashboard is not installed")
    return FileResponse(index)


class DomainInput(BaseModel):
    name: str = Field(min_length=3, max_length=253)
    asking_price_usd: float | None = Field(default=None, ge=0)

class WatchlistInput(BaseModel):
    domain: str = Field(min_length=3, max_length=253)
    target_buy_price_usd: float | None = Field(default=None, ge=0)
    target_sell_price_usd: float | None = Field(default=None, ge=0)

class MemoryInput(BaseModel):
    memory_key: str = Field(min_length=1, max_length=120)
    category: str = Field(min_length=1, max_length=80)
    content: str = Field(min_length=1, max_length=5000)
    source_reference: str | None = Field(default=None, max_length=2048)
    confidence: Literal["verified", "supported", "unverified", "synthetic"] = "unverified"

class GoDaddyAvailabilityInput(BaseModel):
    domains: list[str] = Field(min_length=1, max_length=50)

class EvidenceInput(BaseModel):
    domain: str = Field(min_length=3, max_length=253)
    marketplace: str = Field(min_length=1, max_length=80)
    evidence_type: Literal["asking_price", "current_bid", "completed_sale", "appraisal", "synthetic_fixture"]
    price: float | None = Field(default=None, ge=0)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    source_url: str | None = Field(default=None, max_length=2048)
    source_reference: str | None = Field(default=None, max_length=255)
    observed_at: datetime | None = None
    is_synthetic: bool = False

@app.get("/health")
def health():
    return {"status": "ok", "mode": "paper", "live_trading_enabled": False,
            "database": "configured"}

@app.post("/domains")
def add_domain(payload: DomainInput, session: Session = Depends(session_scope)):
    try:
        name = normalize_domain(payload.name)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    existing = session.exec(select(DomainRecord).where(DomainRecord.name == name)).first()
    if existing:
        raise HTTPException(409, "Domain already exists")
    row = DomainRecord(name=name, asking_price_usd=payload.asking_price_usd)
    session.add(row)
    session.add(AuditEvent(event_type="domain.created", subject=name,
                           detail="Domain added to local research portfolio"))
    session.commit()
    session.refresh(row)
    return row

@app.get("/domains")
def list_domains(session: Session = Depends(session_scope)):
    return session.exec(select(DomainRecord).order_by(DomainRecord.created_at.desc())).all()

@app.get("/domains/{name}/valuation")
def value_domain(name: str):
    try:
        normalized = normalize_domain(name)
        result = baseline_valuation(normalized)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    return {"domain": normalized, "low_usd": result.low, "mid_usd": result.mid,
        "high_usd": result.high, "confidence": result.confidence,
        "explanation": result.explanation}

@app.get("/domains/{name}/decision")
def domain_decision(name: str, session: Session = Depends(session_scope)):
    try:
        normalized = normalize_domain(name)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    row = session.exec(select(DomainRecord).where(DomainRecord.name == normalized)).first()
    if row is None:
        raise HTTPException(404, "Domain not found in portfolio")
    return evaluate_domain(normalized, row.asking_price_usd, settings.paper_capital_usd)

@app.post("/evidence")
def add_evidence(payload: EvidenceInput, session: Session = Depends(session_scope)):
    try:
        domain = normalize_domain(payload.domain)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    if not payload.is_synthetic and not (payload.source_url or payload.source_reference):
        raise HTTPException(422, "Non-synthetic evidence requires source_url or source_reference")
    if payload.evidence_type == "completed_sale" and payload.price is None:
        raise HTTPException(422, "Completed-sale evidence requires a price")
    row = MarketEvidence(domain=domain, marketplace=payload.marketplace.strip(),
        evidence_type=payload.evidence_type, price=payload.price,
        currency=payload.currency.upper(), source_url=payload.source_url,
        source_reference=payload.source_reference,
        observed_at=payload.observed_at or datetime.now(timezone.utc),
        is_synthetic=payload.is_synthetic)
    session.add(row)
    session.add(AuditEvent(event_type="market.evidence_added", subject=domain,
        detail=f"{payload.evidence_type} from {payload.marketplace}; synthetic={payload.is_synthetic}"))
    session.commit()
    session.refresh(row)
    return row

@app.get("/evidence/{domain}")
def list_evidence(domain: str, session: Session = Depends(session_scope)):
    try:
        normalized = normalize_domain(domain)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    return session.exec(select(MarketEvidence).where(MarketEvidence.domain == normalized)
        .order_by(MarketEvidence.observed_at.desc())).all()

@app.get("/audit")
def audit_log(session: Session = Depends(session_scope)):
    return session.exec(select(AuditEvent).order_by(AuditEvent.created_at.desc())).all()

@app.post("/live/{action}")
def block_live_action(action: str):
    raise HTTPException(403, "Live financial and ownership actions are disabled by policy.")

@app.get("/connectors")
def list_connectors():
    configured = available_connectors()
    known = ["godaddy_auctions", "afternic", "sedo", "atom"]
    return {"connectors": [{"name": "demo", "configured": True, "mode": "synthetic_demo"}] +
        [{"name": name, "configured": name in configured,
          "mode": "read_only" if name in configured else "disabled_pending_credentials_or_approval"}
         for name in known]}

@app.get("/connectors/demo/search")
async def demo_market_search(q: str):
    connector = available_connectors()["demo"]
    records = await connector.search(q)
    return {"mode": "synthetic_demo", "results": [record.__dict__ for record in records]}

@app.post("/watchlist")
def add_watchlist(payload: WatchlistInput, session: Session = Depends(session_scope)):
    try:
        domain = normalize_domain(payload.domain)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    exists = session.exec(select(DomainRecord).where(DomainRecord.name == domain)).first()
    if exists is None:
        raise HTTPException(404, "Add the domain to the portfolio before watching it")
    current = session.exec(select(WatchlistRecord).where(WatchlistRecord.domain == domain)).first()
    if current:
        raise HTTPException(409, "Domain already exists in watchlist")
    row = WatchlistRecord(domain=domain, target_buy_price_usd=payload.target_buy_price_usd,
        target_sell_price_usd=payload.target_sell_price_usd)
    session.add(row)
    session.add(AuditEvent(event_type="watchlist.created", subject=domain, detail="Watch rule created"))
    session.commit()
    session.refresh(row)
    return row

@app.get("/watchlist")
def get_watchlist(session: Session = Depends(session_scope)):
    return session.exec(select(WatchlistRecord).order_by(WatchlistRecord.created_at.desc())).all()

@app.get("/alerts/evaluate")
def evaluate_alerts(session: Session = Depends(session_scope)):
    rules = session.exec(select(WatchlistRecord).where(WatchlistRecord.active == True)).all()
    triggered = []
    created_notifications = 0
    for rule in rules:
        domain_row = session.exec(select(DomainRecord).where(DomainRecord.name == rule.domain)).first()
        if domain_row and rule.target_buy_price_usd is not None and domain_row.asking_price_usd is not None:
            if domain_row.asking_price_usd <= rule.target_buy_price_usd:
                triggered.append({"domain": rule.domain, "type": "buy_price_watch",
                    "asking_price_usd": domain_row.asking_price_usd,
                    "target_buy_price_usd": rule.target_buy_price_usd,
                    "action": "notify_for_manual_review", "automated_purchase": False})
                dedupe = f"buy:{rule.domain}:{domain_row.asking_price_usd}:{rule.target_buy_price_usd}"
                prior = session.exec(select(NotificationRecord).where(NotificationRecord.dedupe_key == dedupe)).first()
                if prior is None:
                    session.add(NotificationRecord(dedupe_key=dedupe, notification_type="buy_price_watch",
                        title=f"Price threshold reached: {rule.domain}",
                        body=f"Observed asking price ${domain_row.asking_price_usd:.2f} is at or below your ${rule.target_buy_price_usd:.2f} target. Manual review only.",
                        severity="notice"))
                    created_notifications += 1
    if created_notifications:
        session.commit()
    return {"triggered": triggered, "new_in_app_notifications": created_notifications,
            "notification_delivery": "in_app_only", "external_push_configured": False,
            "live_actions_enabled": False}


@app.get("/agent/analyze/{name}")
def agent_analyze_domain(name: str, session: Session = Depends(session_scope)):
    try:
        normalized = normalize_domain(name)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    evidence = session.exec(select(MarketEvidence).where(MarketEvidence.domain == normalized)).all()
    report = analyze_domain(normalized, evidence, settings.paper_capital_usd)
    session.add(AuditEvent(event_type="agent.analysis_completed", subject=normalized,
        detail=f"Local evidence analysis; records={report['evidence']['total_non_synthetic_records']}"))
    session.commit()
    return report


@app.get("/agent/forecast/{name}")
def agent_forecast_domain(name: str, horizon_days: int = 30, session: Session = Depends(session_scope)):
    try:
        normalized = normalize_domain(name)
        report = forecast_domain_price(normalized,
            session.exec(select(MarketEvidence).where(MarketEvidence.domain == normalized)).all(),
            horizon_days=horizon_days)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    session.add(AuditEvent(event_type="agent.forecast_requested", subject=normalized,
        detail=f"Forecast status={report['status']}; horizon={horizon_days} days"))
    session.commit()
    return report


@app.get("/agent/local-model/status")
def local_model_status():
    return {"enabled": settings.local_llm_enabled, "provider": "ollama_local",
        "model": settings.ollama_model if settings.local_llm_enabled else None,
        "endpoint": "localhost_only", "live_actions_enabled": False}


@app.post("/agent/local-model/analyze/{name}")
async def local_model_analyze(name: str, session: Session = Depends(session_scope)):
    if not settings.local_llm_enabled:
        raise HTTPException(503, "Local model is disabled. Set LOCAL_LLM_ENABLED=true after installing Ollama locally.")
    try:
        normalized = normalize_domain(name)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    evidence = session.exec(select(MarketEvidence).where(MarketEvidence.domain == normalized)).all()
    report = analyze_domain(normalized, evidence, settings.paper_capital_usd)
    try:
        result = await generate_local_commentary(base_url=settings.ollama_base_url,
            model=settings.ollama_model, analysis=report,
            timeout_seconds=settings.ollama_timeout_seconds)
    except (ValueError, HTTPException) as exc:
        raise HTTPException(502, f"Local model request rejected: {str(exc)}")
    except Exception as exc:
        raise HTTPException(502, f"Local model unavailable: {type(exc).__name__}")
    session.add(AuditEvent(event_type="agent.local_model_analysis", subject=normalized,
        detail=f"Local model commentary generated by {settings.ollama_model}; advisory only"))
    session.commit()
    return result

@app.post("/agent/memory")
def save_agent_memory(payload: MemoryInput, session: Session = Depends(session_scope)):
    row = session.exec(select(AgentMemory).where(AgentMemory.memory_key == payload.memory_key)).first()
    if row is None:
        row = AgentMemory(memory_key=payload.memory_key, category=payload.category,
            content=payload.content, source_reference=payload.source_reference, confidence=payload.confidence)
    else:
        row.category = payload.category
        row.content = payload.content
        row.source_reference = payload.source_reference
        row.confidence = payload.confidence
        row.updated_at = datetime.now(timezone.utc)
    session.add(row)
    session.add(AuditEvent(event_type="agent.memory_updated", subject=payload.memory_key,
        detail=f"Memory updated; confidence={payload.confidence}"))
    session.commit()
    session.refresh(row)
    return row

@app.get("/agent/memory")
def list_agent_memory(session: Session = Depends(session_scope)):
    return session.exec(select(AgentMemory).order_by(AgentMemory.updated_at.desc())).all()

@app.get("/notifications")
def get_notifications(unread_only: bool = False, session: Session = Depends(session_scope)):
    query = select(NotificationRecord).order_by(NotificationRecord.created_at.desc())
    if unread_only:
        query = query.where(NotificationRecord.is_read == False)
    return session.exec(query).all()

@app.post("/notifications/{notification_id}/read")
def mark_notification_read(notification_id: int, session: Session = Depends(session_scope)):
    row = session.get(NotificationRecord, notification_id)
    if row is None:
        raise HTTPException(404, "Notification not found")
    row.is_read = True
    session.add(row)
    session.commit()
    session.refresh(row)
    return row

@app.get("/service-worker.js", include_in_schema=False)
def service_worker():
    script = WEB_DIR / "sw.js"
    if not script.exists():
        raise HTTPException(404, "Service worker is not installed")
    return FileResponse(script, media_type="application/javascript",
        headers={"Service-Worker-Allowed": "/", "Cache-Control": "no-cache"})

@app.post("/connectors/godaddy/availability")
async def godaddy_availability(payload: GoDaddyAvailabilityInput, session: Session = Depends(session_scope)):
    connector = available_connectors().get("godaddy_auctions")
    if connector is None:
        raise HTTPException(503, "GoDaddy Auctions connector is not configured. Set GODADDY_API_KEY in the server environment.")
    try:
        domains = [normalize_domain(value) for value in payload.domains]
        observations = await connector.check_domains(domains)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    except Exception as exc:
        raise HTTPException(502, f"GoDaddy read-only API request failed: {type(exc).__name__}")
    saved = 0
    for item in observations:
        evidence_type = "current_bid" if item.price is not None else "availability_check"
        session.add(MarketEvidence(domain=item.domain, marketplace=item.marketplace,
            evidence_type=evidence_type, price=item.price_usd, currency="USD",
            source_url=item.source_url, observed_at=datetime.fromisoformat(item.observed_at),
            is_synthetic=False, source_reference=item.evidence_note[:255]))
        session.add(AuditEvent(event_type="market.godaddy_checked", subject=item.domain,
            detail=item.evidence_note))
        saved += 1
    if saved:
        session.commit()
    return {"marketplace": "GoDaddy Auctions", "read_only": True,
        "results_saved": saved, "results": [item.__dict__ for item in observations],
        "bidding_enabled": False, "purchases_enabled": False}

@app.post("/connectors/afternic/portfolio-sync")
async def afternic_portfolio_sync(limit: int = 50, offset: int = 0, session: Session = Depends(session_scope)):
    connector = available_connectors().get("afternic")
    if connector is None:
        raise HTTPException(503, "Afternic API credentials are not configured. Set AFTERNIC_API_KEY and AFTERNIC_API_SECRET.")
    try:
        observations = await connector.get_portfolio(limit=limit, offset=offset)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    except Exception as exc:
        raise HTTPException(502, f"Afternic read-only API request failed: {type(exc).__name__}")
    saved = 0
    for item in observations:
        session.add(MarketEvidence(domain=item.domain, marketplace=item.marketplace,
            evidence_type="asking_price", price=item.price_usd, currency="USD",
            source_url=item.source_url, observed_at=datetime.fromisoformat(item.observed_at),
            is_synthetic=False, source_reference=item.evidence_note[:255]))
        session.add(AuditEvent(event_type="market.afternic_synced", subject=item.domain,
            detail=item.evidence_note))
        saved += 1
    if saved:
        session.commit()
    return {"marketplace": "Afternic", "read_only": True, "results_saved": saved,
        "results": [item.__dict__ for item in observations], "listing_changes_enabled": False}

@app.post("/connectors/sedo/search")
async def sedo_search(q: str, tld: str = "%", result_size: int = 25, session: Session = Depends(session_scope)):
    connector = available_connectors().get("sedo")
    if connector is None:
        raise HTTPException(503, "Sedo API partner credentials are not configured or not approved.")
    try:
        observations = await connector.search(q, tld=tld, result_size=result_size)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    except Exception as exc:
        raise HTTPException(502, f"Sedo read-only API request failed: {type(exc).__name__}")
    for item in observations:
        session.add(MarketEvidence(domain=item.domain, marketplace=item.marketplace,
            evidence_type="asking_price", price=item.price, currency=item.currency,
            source_url=item.source_url, observed_at=datetime.fromisoformat(item.observed_at),
            is_synthetic=False, source_reference=item.evidence_note[:255]))
        session.add(AuditEvent(event_type="market.sedo_searched", subject=item.domain,
            detail=item.evidence_note))
    if observations:
        session.commit()
    return {"marketplace": "Sedo", "read_only": True, "results_saved": len(observations),
        "results": [item.__dict__ for item in observations], "listing_changes_enabled": False}
