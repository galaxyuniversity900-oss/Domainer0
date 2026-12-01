from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from statistics import median
from typing import Any

from app.models import MarketEvidence
from app.valuation import baseline_valuation, normalize_domain


PRICE_TYPES = {"asking_price", "current_bid", "completed_sale", "appraisal"}


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def analyze_domain(domain: str, evidence: list[MarketEvidence], paper_capital_usd: float = 5.0) -> dict[str, Any]:
    name = normalize_domain(domain)
    real = [item for item in evidence if item.domain == name and not item.is_synthetic]
    priced = [item for item in real if item.price is not None and item.price >= 0 and item.evidence_type in PRICE_TYPES]
    completed = [item for item in priced if item.evidence_type == "completed_sale" and item.currency == "USD"]
    asks = [item for item in priced if item.evidence_type == "asking_price" and item.currency == "USD"]
    bids = [item for item in priced if item.evidence_type == "current_bid" and item.currency == "USD"]
    currencies = dict(Counter(item.currency for item in priced))
    baseline = baseline_valuation(name)

    completed_prices = [float(item.price) for item in completed]
    ask_prices = [float(item.price) for item in asks]
    bid_prices = [float(item.price) for item in bids]
    sale_median = median(completed_prices) if completed_prices else None
    latest_ask = max(asks, key=lambda x: _utc(x.observed_at)) if asks else None
    latest_bid = max(bids, key=lambda x: _utc(x.observed_at)) if bids else None

    evidence_quality = "insufficient"
    if completed:
        evidence_quality = "completed_sale_evidence"
    elif asks or bids:
        evidence_quality = "market_asking_or_bid_evidence"

    if sale_median is not None:
        estimated_value = round(float(sale_median), 2)
        valuation_basis = "median_verified_usd_completed_sales_for_exact_domain"
        confidence = "low"
    else:
        estimated_value = None
        valuation_basis = "no_verified_completed_sale_comparables"
        confidence = "very_low"

    buy_target = None
    sell_target = None
    if sale_median is not None:
        buy_target = round(min(paper_capital_usd, sale_median * 0.25), 2)
        sell_target = round(sale_median * 1.5, 2)

    warnings = []
    if not real:
        warnings.append("No non-synthetic market evidence is recorded for this domain.")
    if not completed:
        warnings.append("No verified USD completed-sale evidence exists for this exact domain.")
    if any(item.currency != "USD" for item in priced):
        warnings.append("Non-USD prices are retained in original currency and excluded from USD calculations.")
    if any(_utc(item.observed_at) > datetime.now(timezone.utc) for item in priced):
        warnings.append("Some evidence has a future observation timestamp and requires review.")
    if any(item.evidence_type == "appraisal" for item in priced):
        warnings.append("Appraisals are not treated as completed transactions.")
    if not buy_target:
        warnings.append("No defensible buy target can be calculated from completed sales.")
    if not sell_target:
        warnings.append("No defensible sell target can be calculated from completed sales.")

    return {
        "domain": name,
        "agent_mode": "local_deterministic_evidence_analysis",
        "decision": "manual_review_required",
        "evidence": {
            "total_non_synthetic_records": len(real),
            "priced_records": len(priced),
            "completed_sales_usd": len(completed),
            "asking_prices_usd": len(asks),
            "current_bids_usd": len(bids),
            "currency_counts": currencies,
            "completed_sale_median_usd": round(float(sale_median), 2) if sale_median is not None else None,
            "asking_price_range_usd": [min(ask_prices), max(ask_prices)] if ask_prices else None,
            "latest_bid_usd": float(latest_bid.price) if latest_bid else None,
        },
        "valuation": {
            "estimated_value_usd": estimated_value,
            "baseline_heuristic_usd": baseline.mid,
            "basis": valuation_basis,
            "confidence": confidence,
        },
        "strategy": {
            "buy_target_usd": buy_target,
            "sell_target_usd": sell_target,
            "paper_capital_usd": round(paper_capital_usd, 2),
            "recommendation": "research_only" if estimated_value is None else "compare_fees_and_liquidity_before_manual_decision",
        },
        "forecast": {
            "status": "not_available",
            "reason": "A domain-specific forecast requires at least three timestamped USD observations spanning 14 days; asking prices are not completed sales.",
        },
        "warnings": warnings,
        "live_actions_enabled": False,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


def forecast_domain_price(domain: str, evidence: list[MarketEvidence], horizon_days: int = 30) -> dict[str, Any]:
    name = normalize_domain(domain)
    if not 1 <= horizon_days <= 90:
        raise ValueError("horizon_days must be between 1 and 90")
    observations = [
        item for item in evidence
        if item.domain == name and not item.is_synthetic and item.currency == "USD"
        and item.price is not None and item.price >= 0
        and item.evidence_type in {"asking_price", "current_bid"}
    ]
    observations.sort(key=lambda item: _utc(item.observed_at))
    if len(observations) < 3:
        return {"domain": name, "status": "insufficient_data", "observations": len(observations),
                "minimum_observations": 3, "forecast_usd": None, "direction": "unknown",
                "confidence": "none", "live_actions_enabled": False}
    first = _utc(observations[0].observed_at)
    last = _utc(observations[-1].observed_at)
    span_days = (last - first).total_seconds() / 86400
    if span_days < 14:
        return {"domain": name, "status": "insufficient_history", "observations": len(observations),
                "history_days": round(span_days, 2), "minimum_history_days": 14,
                "forecast_usd": None, "direction": "unknown", "confidence": "none",
                "live_actions_enabled": False}

    xs = [(_utc(item.observed_at) - first).total_seconds() / 86400 for item in observations]
    ys = [float(item.price) for item in observations]
    x_mean = sum(xs) / len(xs)
    y_mean = sum(ys) / len(ys)
    denominator = sum((x - x_mean) ** 2 for x in xs)
    if denominator == 0:
        return {"domain": name, "status": "insufficient_history", "observations": len(observations),
                "forecast_usd": None, "direction": "unknown", "confidence": "none",
                "live_actions_enabled": False}
    slope = sum((x - x_mean) * (y - y_mean) for x, y in zip(xs, ys)) / denominator
    projected = max(0.0, y_mean + slope * ((xs[-1] + horizon_days) - x_mean))
    latest = ys[-1]
    change = ((projected - latest) / latest * 100) if latest > 0 else None
    direction = "flat" if change is not None and abs(change) < 2 else (
        "up" if change is not None and change > 0 else "down" if change is not None else "unknown"
    )
    return {
        "domain": name,
        "status": "experimental_linear_projection",
        "observations": len(observations),
        "history_days": round(span_days, 2),
        "horizon_days": horizon_days,
        "latest_observed_price_usd": round(latest, 2),
        "forecast_usd": round(projected, 2),
        "projected_change_percent": round(change, 2) if change is not None else None,
        "direction": direction,
        "confidence": "very_low",
        "method": "ordinary_least_squares_on_domain_specific_asking_and_bid_observations",
        "limitations": ["Not a trained market model.", "Asking prices and bids are not completed-sale prices.",
                        "A linear trend may not persist and must not be used as an automatic trade signal."],
        "live_actions_enabled": False,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
