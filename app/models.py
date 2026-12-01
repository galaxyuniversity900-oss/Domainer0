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
class WatchlistRecord(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    domain: str = Field(index=True, unique=True)
    target_buy_price_usd: float | None = None
    target_sell_price_usd: float | None = None
    active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class AgentMemory(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    memory_key: str = Field(index=True, unique=True)
    category: str = Field(index=True)
    content: str
    source_reference: str | None = None
    confidence: str = "unverified"
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
class NotificationRecord(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    dedupe_key: str = Field(index=True, unique=True)
    notification_type: str = Field(index=True)
    title: str
    body: str
    severity: str = "info"
    is_read: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
