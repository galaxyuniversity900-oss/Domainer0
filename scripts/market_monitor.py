from __future__ import annotations

import argparse
import asyncio
import logging
from datetime import datetime

from sqlmodel import Session, select

from app.config import settings
from app.connectors.registry import available_connectors
from app.db import engine, init_db
from app.models import AuditEvent, MarketEvidence, NotificationRecord, WatchlistRecord

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("domain-sentinel-monitor")


def _manual_alert(session: Session, domain: str, direction: str, observed: float, target: float) -> bool:
    dedupe = f"market-watch:{domain}:{direction}:{observed:.6f}:{target:.6f}"
    if session.exec(select(NotificationRecord).where(NotificationRecord.dedupe_key == dedupe)).first():
        return False
    session.add(NotificationRecord(
        dedupe_key=dedupe,
        notification_type="market_price_watch",
        title=f"Marketplace threshold reached: {domain}",
        body=("GoDaddy Auctions reported " + direction + " $" + format(observed, ".2f") +
              "; your configured threshold is $" + format(target, ".2f") +
              ". This is a manual-review alert only."),
        severity="notice",
    ))
    return True


async def monitor_once() -> dict:
    init_db()
    connectors = available_connectors()
    connector = connectors.get("godaddy_auctions")
    if connector is None:
        log.info("GoDaddy connector is not configured; no marketplace request was made.")
        return {"domains_checked": 0, "observations_saved": 0, "alerts_created": 0,
                "status": "connector_not_configured"}
    with Session(engine) as session:
        rules = session.exec(select(WatchlistRecord).where(WatchlistRecord.active == True)).all()
        domains = list(dict.fromkeys(rule.domain for rule in rules))
        rule_by_domain = {rule.domain: rule for rule in rules}
        observations_saved = 0
        alerts_created = 0
        for offset in range(0, len(domains), 50):
            batch = domains[offset:offset + 50]
            try:
                observations = await connector.check_domains(batch)
            except Exception as exc:
                log.error("GoDaddy read-only monitor batch failed: %s", type(exc).__name__)
                session.add(AuditEvent(event_type="monitor.batch_failed", subject="godaddy_auctions",
                    detail=f"Read-only monitor batch failed: {type(exc).__name__}"))
                session.commit()
                continue
            for item in observations:
                session.add(MarketEvidence(
                    domain=item.domain, marketplace=item.marketplace,
                    evidence_type=item.observation_type, price=item.price,
                    currency=item.currency, source_url=item.source_url,
                    observed_at=datetime.fromisoformat(item.observed_at),
                    is_synthetic=False, source_reference=item.evidence_note[:255],
                ))
                observations_saved += 1
                rule = rule_by_domain.get(item.domain)
                if rule and item.price is not None and item.currency == "USD":
                    if rule.target_buy_price_usd is not None and item.price <= rule.target_buy_price_usd:
                        alerts_created += int(_manual_alert(session, item.domain, "market price at/below buy target",
                            item.price, rule.target_buy_price_usd))
                    if rule.target_sell_price_usd is not None and item.price >= rule.target_sell_price_usd:
                        alerts_created += int(_manual_alert(session, item.domain, "market price at/above sell target",
                            item.price, rule.target_sell_price_usd))
            session.add(AuditEvent(event_type="monitor.batch_completed", subject="godaddy_auctions",
                detail=f"Read-only monitor observations saved={len(observations)}"))
            session.commit()
    return {"domains_checked": len(domains), "observations_saved": observations_saved,
            "alerts_created": alerts_created, "status": "completed_read_only"}


async def run(interval_seconds: int, once: bool) -> None:
    if not settings.market_monitor_enabled:
        log.warning("Market monitor disabled. Set MARKET_MONITOR_ENABLED=true to opt in.")
        return
    if interval_seconds < 3600:
        raise ValueError("Monitor interval must be at least 3600 seconds.")
    while True:
        result = await monitor_once()
        log.info("Monitor cycle: %s", result)
        if once:
            return
        await asyncio.sleep(interval_seconds)


def main() -> None:
    parser = argparse.ArgumentParser(description="DOMAIN SENTINEL read-only marketplace monitor")
    parser.add_argument("--once", action="store_true", help="Run one monitoring cycle and exit")
    parser.add_argument("--interval", type=int, default=settings.market_monitor_interval_seconds)
    args = parser.parse_args()
    asyncio.run(run(args.interval, args.once))


if __name__ == "__main__":
    main()
