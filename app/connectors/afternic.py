from datetime import datetime, timezone
import httpx
from app.connectors.base import MarketObservation

BASE_URL = "https://api.afternic.com/v3/aftermarket/customers/my/domains"

def parse_portfolio_response(payload: dict) -> list[MarketObservation]:
    results = []
    now = datetime.now(timezone.utc).isoformat()
    for item in payload.get("domains", []):
        domain = str(item.get("name", "")).strip().lower()
        if not domain:
            continue
        raw_price = item.get("buynowPrice")
        price = float(raw_price) / 1_000_000 if isinstance(raw_price, (int, float)) else None
        observed = item.get("updatedAt") or item.get("listedAt") or now
        try:
            observed = datetime.fromisoformat(str(observed).replace("Z", "+00:00")).isoformat()
        except ValueError:
            observed = now
        status = str(item.get("listStatus", "unknown"))
        results.append(MarketObservation(domain=domain, marketplace="Afternic",
            observation_type="asking_price", price_usd=price, source_url=BASE_URL,
            observed_at=observed, is_synthetic=False,
            evidence_note=f"Afternic portfolio listing status={status}; Buy Now price normalized from micro-units."))
    return results

class AfternicPortfolioConnector:
    name = "afternic"

    def __init__(self, api_key: str, api_secret: str):
        if not api_key or not api_secret:
            raise ValueError("Afternic API key and secret are required")
        self._auth = (api_key, api_secret)

    async def get_portfolio(self, limit: int = 50, offset: int = 0) -> list[MarketObservation]:
        if not 1 <= limit <= 50 or offset < 0:
            raise ValueError("Afternic page size must be 1–50 and offset non-negative")
        headers = {"User-Agent": "DOMAIN-SENTINEL/0.4", "Accept": "application/json", "Authorization": f"sso-key {self._auth[0]}:{self._auth[1]}"}
        params = {"limit": limit, "offset": offset, "order": "NAME_ASC"}
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.get(BASE_URL, params=params, headers=headers)
            response.raise_for_status()
            return parse_portfolio_response(response.json())
