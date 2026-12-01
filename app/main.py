from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, Field
from sqlmodel import Session, select
from app.config import settings
from app.valuation import normalize_domain, baseline_valuation
from app.db import init_db, session_scope
from app.models import DomainRecord, AuditEvent
from app.connectors.registry import available_connectors

app = FastAPI(title=settings.app_name, version="0.2.0",
    description="Paper-only domain intelligence API. Live transactions are disabled.")

class DomainInput(BaseModel):
    name: str = Field(min_length=3, max_length=253)
    asking_price_usd: float | None = Field(default=None, ge=0)

@app.on_event("startup")
def startup() -> None:
    init_db()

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

@app.get("/audit")
def audit_log(session: Session = Depends(session_scope)):
    return session.exec(select(AuditEvent).order_by(AuditEvent.created_at.desc())).all()

@app.post("/live/{action}")
def block_live_action(action: str):
    raise HTTPException(403, "Live financial and ownership actions are disabled by policy.")

@app.get("/connectors")
def list_connectors():
    return {"connectors": [{"name": name, "mode": "synthetic_demo" if name == "demo" else "read_only"} 
                           for name in available_connectors()]}

@app.get("/connectors/demo/search")
async def demo_market_search(q: str):
    connector = available_connectors()["demo"]
    records = await connector.search(q)
    return {"mode": "synthetic_demo", "results": [record.__dict__ for record in records]}
