from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from app.config import settings
from app.valuation import normalize_domain, baseline_valuation

app = FastAPI(title=settings.app_name, version="0.1.0",
    description="Paper-only domain intelligence API. Live transactions are disabled.")
domains: dict[str, dict] = {}

class DomainInput(BaseModel):
    name: str = Field(min_length=3, max_length=253)
    asking_price_usd: float | None = Field(default=None, ge=0)

@app.get("/health")
def health():
    return {"status":"ok","mode":"paper","live_trading_enabled":False}

@app.post("/domains")
def add_domain(payload: DomainInput):
    try: name = normalize_domain(payload.name)
    except ValueError as exc: raise HTTPException(422, str(exc))
    if name in domains: raise HTTPException(409, "Domain already exists")
    domains[name] = {"name":name,"asking_price_usd":payload.asking_price_usd}
    return domains[name]

@app.get("/domains")
def list_domains():
    return list(domains.values())

@app.get("/domains/{name}/valuation")
def value_domain(name: str):
    try: result = baseline_valuation(name)
    except ValueError as exc: raise HTTPException(422, str(exc))
    return {"domain":normalize_domain(name),"low_usd":result.low,"mid_usd":result.mid,
        "high_usd":result.high,"confidence":result.confidence,"explanation":result.explanation}

@app.post("/live/{action}")
def block_live_action(action: str):
    raise HTTPException(403, "Live financial and ownership actions are disabled by policy.")
