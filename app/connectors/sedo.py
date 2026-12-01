from datetime import datetime, timezone
from xml.etree import ElementTree as ET
import httpx
from app.connectors.base import MarketObservation

BASE_URL = "https://api.sedo.com/api/v1/DomainSearch"
CURRENCIES = {0: "EUR", 1: "USD", 2: "GBP"}

def parse_domain_search_xml(xml_text: str) -> list[MarketObservation]:
    root = ET.fromstring(xml_text)
    if root.tag.upper().endswith("SEDOFAULT"):
        fault = root.findtext("faultstring") or "Sedo API returned a fault"
        raise ValueError(fault)
    now = datetime.now(timezone.utc).isoformat()
    results = []
    for item in root.findall(".//item"):
        domain = (item.findtext("domain") or "").strip().lower()
        if not domain:
            continue
        try:
            price = float(item.findtext("price") or 0)
            currency_code = int(item.findtext("currency") or 1)
        except ValueError:
            continue
        currency = CURRENCIES.get(currency_code)
        if currency is None:
            continue
        results.append(MarketObservation(domain=domain, marketplace="Sedo",
            observation_type="asking_price", price_usd=price if price > 0 else None,
            source_url=item.findtext("url") or "https://sedo.com/", observed_at=now,
            is_synthetic=False, evidence_note=f"Sedo search result; source currency={currency}; rank={item.findtext('rank') or 'unknown'}."))
        results[-1].__dict__["currency"] = currency
    return results

class SedoSearchConnector:
    name = "sedo"

    def __init__(self, partner_id: int, sign_key: str):
        if not partner_id or not sign_key:
            raise ValueError("Sedo partner ID and sign key are required")
        self._partner_id = partner_id
        self._sign_key = sign_key

    async def search(self, keyword: str, tld: str = "%", result_size: int = 25) -> list[MarketObservation]:
        params = {"partnerid": self._partner_id, "signkey": self._sign_key,
            "output_method": "xml", "keyword": keyword, "tld": tld,
            "kwtype": "C", "no_hyphen": 1, "no_numeral": 0, "no_idn": 0,
            "resultsize": min(max(result_size, 1), 100), "language": "en"}
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.get(BASE_URL, params=params)
            response.raise_for_status()
            return parse_domain_search_xml(response.text)
