from datetime import datetime, timezone
from sqlmodel import SQLModel, Field

class DomainRecord(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(index=True, unique=True)
    asking_price_usd: float | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class AuditEvent(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    event_type: str
    subject: str
    detail: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class MarketEvidence(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    domain: str = Field(index=True)
    marketplace: str = Field(index=True)
    evidence_type: str
    price: float | None = None
    currency: str = "USD"
    source_url: str | None = None
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_synthetic: bool = False
    source_reference: str | None = None
