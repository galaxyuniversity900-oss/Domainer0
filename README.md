# DOMAIN SENTINEL

Domain investment research and portfolio intelligence — Web, Android and Windows roadmap.

## Safety status
**Paper-only.** Live bids, purchases, payments, ownership transfers and production listing changes are disabled. The USD 5 starting capital is a simulation budget, not a claim that a domain can be acquired at that price.

## Current implementation
- FastAPI backend with domain create/list and valuation endpoints.
- SQLite/PostgreSQL persistence through SQLModel.
- Audit event records for domain creation.
- Explainable baseline valuation marked **very low confidence**.
- Synthetic demo connector, explicitly labelled as synthetic (not live marketplace inventory).
- GitHub Actions CI for compile/test, with a scheduled daily run and run summary.
- Implementation and operations specifications under docs/.

## Local development
```bash
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows PowerShell:
# .venv\\Scripts\\Activate.ps1
python -m pip install -e ".[dev]"
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs.

## Tests
```bash
pytest -q
python -m compileall -q app tests
```

## Current limitations
Marketplace connectors are not yet authenticated or connected to live inventory. No completed-sales dataset, trained forecasting model, agent memory service, Web UI, Android app or Windows app is claimed as complete. Provider integrations require verified API eligibility, terms and least-privilege read-only access before implementation.

See:
- docs/IMPLEMENTATION_SPEC.md
- docs/OPERATIONS.md
