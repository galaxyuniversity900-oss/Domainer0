from dataclasses import asdict
from app.valuation import baseline_valuation

def evaluate_domain(domain: str, asking_price_usd: float | None, capital_usd: float = 5.0) -> dict:
    value = baseline_valuation(domain)
    if asking_price_usd is None:
        action = "insufficient_data"
        reasons = ["No verified asking price supplied."]
    elif asking_price_usd < 0:
        action = "reject_invalid_price"
        reasons = ["Asking price cannot be negative."]
    elif asking_price_usd > capital_usd:
        action = "outside_simulation_budget"
        reasons = [f"Asking price exceeds the ${capital_usd:.2f} paper budget."]
    else:
        action = "manual_research_only"
        reasons = ["Price is within the paper budget, but the valuation is an untrained heuristic."]
    return {
        "domain": domain, "recommendation": action,
        "asking_price_usd": asking_price_usd, "paper_capital_usd": capital_usd,
        "valuation": asdict(value), "confidence": "very_low",
        "live_action_permitted": False, "reasons": reasons,
        "required_before_investment": [
            "Verified completed-sale comparables", "Marketplace and transfer fees",
            "Renewal cost and expiry status", "Trademark and reputation screening",
            "Independent human review"
        ]
    }
