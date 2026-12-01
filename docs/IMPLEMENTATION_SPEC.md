# DOMAIN SENTINEL — Engineering Specification

## Accepted configuration
- Platforms: Web, Android, Windows.
- Markets: GoDaddy Auctions, Afternic, Sedo, Atom, extensible providers.
- Virtual capital: USD 5, hard cap for simulation only.
- Autonomy: autonomous research, monitoring and recommendations; explicit approval for bids, purchases, payments, ownership transfers and irreversible listing changes.
- Cost: local-first and free sources where legally available.
- No live financial operations or production launch without explicit user approval.

## Evidence model
Every observation must retain provider, source URL/API operation, observed timestamp, currency, raw-payload hash, normalization version and freshness. Asking prices, current bids, completed sales, automated appraisals, model estimates and synthetic fixtures must remain separate evidence classes.

## Core modules
1. Domain catalog and IDN normalization.
2. Marketplace connector registry and rate-limited ingestion.
3. Sales evidence and comparable-sales store.
4. Explainable wholesale/retail valuation.
5. Forecasting with time-ordered backtests and calibrated uncertainty.
6. Portfolio, renewal liabilities, cost basis and P&L.
7. Watchlists, alerts, tasks and approvals.
8. Agent orchestration with deny-by-default tool permissions.
9. Audit log, secrets management and observability.

## Integration policy
Provider API access, scopes, account eligibility and terms must be verified before coding each connector. Read-only ingestion comes first. No scraping or access-control bypass. All write endpoints remain disabled until a separately reviewed approval flow exists.

## Forecasting requirements
Use licensed completed-sale data, leakage-safe temporal splits, rolling-origin evaluation, simple baselines, calibrated probabilities and explicit abstention when evidence is insufficient. Report confidence intervals, sample count, holding-cost assumptions and downside scenarios.

## Capital and decision rules
USD 5 is simulation capital, not a claim that a domain can be acquired for $5. Include acquisition price, renewal, transfer, marketplace/payment fees and taxes. Reject simulated acquisitions exceeding available capital.

## Safety
Live bidding, purchase, payment, transfer and live listing mutation are denied by default. Approval must bind exact domain, provider, action, amount, expiry and idempotency key. No credentials or payment profiles may be accessed autonomously.

## Delivery sequence
A. API and tests; B. persistence and audit; C. read-only market connectors; D. sales-data ingestion; E. valuation/backtesting; F. agent workflows; G. web UI; H. Android/Windows clients; I. security, backup/restore and deployment gates.

## Delivery status snapshot (2026-12-01)

### Implemented and committed
- FastAPI API with persistent SQLModel portfolio, audit, market-evidence, watchlist, agent-memory and notification records.
- Baseline valuation and conservative research-only decision engine; the current estimate is explicitly very-low confidence and not a trained market model.
- Read-only GoDaddy Auctions availability, Afternic seller portfolio and Sedo keyword-search connectors. Each is disabled until the required server-side credentials/account access are configured.
- Currency provenance is retained; GoDaddy/Afternic micro-unit prices are normalized and Sedo EUR/USD/GBP amounts remain in their reported currency.
- Deduplicated in-app alerts, foreground browser notification polling after explicit permission, and installable PWA dashboard for Android/Windows browsers.
- Local Docker image/Compose configuration and SQLite backup/restore utilities with integrity checks.
- GitHub Actions compile, JavaScript syntax, pytest, container build and container runtime smoke tests.

### Not yet complete
- Atom integration: official API/MCP access and consent path still require a separately implemented and verified connector.
- Native signed Android APK/AAB and native Windows installer; current clients are the installable Web/PWA.
- Full autonomous LLM agent and local model orchestration; current agent layer is structured memory plus deterministic research/decision workflows.
- Trained price forecasting and sell-timing model backed by a licensed, timestamped completed-sales dataset and leakage-safe backtests.
- Background market monitoring against configured providers; the current scheduled workflow runs CI, not marketplace polling.
- External push/email notifications, user authentication, remote deployment hardening and PostgreSQL backup/restore.

All live bidding, purchase, payment, ownership-transfer and listing-mutation actions remain disabled.
### Native Android client — initial implementation

- Added a Kotlin/Jetpack Compose Android application under `android/` with API URL settings, HTTPS-only transport, health check, portfolio listing and domain creation.
- Added an Android CI job that assembles and uploads an unsigned debug APK.
- This is an initial native client slice, not a feature-complete Android app. Authentication, watchlists, valuation, evidence, alerts, notification channels, offline sync, signed release packaging and device-level tests remain outstanding.
