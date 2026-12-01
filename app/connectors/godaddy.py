from datetime import datetime, timezone
import httpx
from app.connectors.base import MarketObservation

BASE_URL = "https://api.godaddy.com"

def parse_availability_response(payload: dict) -> list[MarketObservation]:
    results = []
    observed_at = datetime.now(timezone.utc).isoformat()
    for item in payload.get("availabilities", []):
        domain = str(item.get("domainName", "")).strip().lower()
        if not domain:
            continue
        listing = item.get("listing") or {}
        currency = listing.get("currencyId", "USD")
        raw_price = listing.get("priceCurrent")
        price = None
        if currency == "USD" and isinstance(raw_price, (int, float)):
            price = float(raw_price) / 1_000_000
        status = str(item.get("status", "UNKNOWN"))
        listing_type = str(listing.get("listingType", "unknown"))
        note = f"GoDaddy availability={status}; listing_type={listing_type}; amounts normalized from micro-units."
        if listing.get("priceRenewal") is not None:
            note += f" Renewal USD={float(listing['priceRenewal']) / 1_000_000:.2f}."
        if listing.get("priceTransfer") is not None:
            note += f" Transfer USD={float(listing['priceTransfer']) / 1_000_000:.2f}."
        results.append(MarketObservation(domain=domain, marketplace="GoDaddy Auctions",
            observation_type="current_bid" if price is not None else "availability_check",
            price_usd=price, source_url=BASE_URL + "/v1/customers/MY/aftermarket/listings/available",
            observed_at=observed_at, is_synthetic=False, evidence_note=note))
    return results

class GoDaddyAuctionsConnector:
    name = "godaddy_auctions"

    def __init__(self, api_key: str, customer_id: str = "MY"):
        if not api_key:
            raise ValueError("GoDaddy API key is required")
        self._api_key = api_key
        self.customer_id = customer_id or "MY"

    async def check_domains(self, domains: list[str]) -> list[MarketObservation]:
        if not 1 <= len(domains) <= 50:
            raise ValueError("GoDaddy availability accepts 1 to 50 domains per request")
        url = f"{BASE_URL}/v1/customers/{self.customer_id}/aftermarket/listings/available?includes=listing"
        headers = {"Authorization": f"sso-key {self._api_key}", "Accept": "application/json",
                   "Content-Type": "application/json"}
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post(url, headers=headers, json={"domains": domains})
            response.raise_for_status()
            return parse_availability_response(response.json())
