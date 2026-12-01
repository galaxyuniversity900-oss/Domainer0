from dataclasses import dataclass
from typing import Protocol

@dataclass(frozen=True)
class MarketObservation:
    domain: str
    marketplace: str
    observation_type: str
    price: float | None
    source_url: str | None
    observed_at: str
    is_synthetic: bool
    evidence_note: str
    currency: str = "USD"

class ReadOnlyMarketplaceConnector(Protocol):
    name: str
    async def search(self, query: str) -> list[MarketObservation]: ...
