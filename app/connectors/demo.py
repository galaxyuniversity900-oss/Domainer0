from datetime import datetime, timezone
from app.connectors.base import MarketObservation

class DemoConnector:
    name = "demo"

    async def search(self, query: str) -> list[MarketObservation]:
        slug = query.strip().lower().replace(" ", "-")
        return [MarketObservation(
            domain=f"{slug}.example",
            marketplace=self.name,
            observation_type="synthetic_fixture",
            price_usd=None,
            source_url=None,
            observed_at=datetime.now(timezone.utc).isoformat(),
            is_synthetic=True,
            evidence_note="Synthetic test fixture. Not a real domain listing or sale."
        )]
