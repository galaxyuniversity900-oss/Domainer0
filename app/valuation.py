import re
from dataclasses import dataclass

@dataclass
class ValuationResult:
    low: float
    mid: float
    high: float
    confidence: str
    explanation: str

def normalize_domain(value: str) -> str:
    value = value.strip().lower().rstrip(".")
    if len(value) > 253 or "." not in value:
        raise ValueError("Fully-qualified domain name required")
    labels = value.split(".")
    if any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", x) for x in labels):
        raise ValueError("Invalid domain syntax")
    return value

def baseline_valuation(domain: str) -> ValuationResult:
    name = normalize_domain(domain)
    label, tld = name.rsplit(".", 1)
    score = 100.0
    if len(label) <= 5: score += 100
    elif len(label) <= 8: score += 45
    elif len(label) > 15: score -= 35
    if label.isalpha(): score += 25
    if "-" in label or any(c.isdigit() for c in label): score -= 35
    score += 75 if tld == "com" else (20 if tld in {"net", "org", "io", "ai"} else -10)
    mid = max(20.0, score)
    return ValuationResult(round(mid*.45,2), round(mid,2), round(mid*2.2,2),
        "very_low", "Untrained heuristic only; no verified comparable sales or live market data.")
