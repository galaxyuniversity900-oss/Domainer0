# DOMAIN SENTINEL

Domain investment research and portfolio intelligence. The current delivery is a local-first FastAPI service with an installable Web/PWA client; native Android and Windows packages remain planned deliverables.

## Safety status
**Paper-only.** Live bids, purchases, payments, ownership transfers and production listing changes are disabled. The USD 5 starting capital is a simulation budget, not a claim that a domain can be acquired at that price.

## Implemented
- FastAPI API with domain portfolio, baseline valuation and conservative research-only decision endpoints.
- SQLite/PostgreSQL persistence via SQLModel.
- Audit log for portfolio, evidence, watchlist and agent-memory changes.
- Market evidence records preserving source, marketplace, type, currency, observation time and synthetic status.
- Watchlist thresholds and deduplicated in-app notifications; no external push/email provider is configured.
- Persistent, auditable agent memory records; this is structured memory storage, not yet an autonomous LLM agent.
- Responsive Web dashboard served from the same origin.
- Installable PWA manifest, app icon and offline shell. API/portfolio data are deliberately not cached by the service worker.
- GoDaddy Auctions, Afternic and Sedo read-only connectors (server-side credentials/partner access required); Atom access gates documented.
- GitHub Actions CI for JavaScript syntax, Python compile/tests and scheduled daily checks.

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

Open http://127.0.0.1:8000. API documentation: http://127.0.0.1:8000/docs.

Run the local container stack with `docker compose up --build`; the API binds to `127.0.0.1:8000` and stores SQLite data in a named Docker volume.

On a supported browser, use the browser's Install App / Add to Home Screen option to install the PWA on Android or Windows. This is not yet a signed native APK or Windows executable.

## Backup and restore (SQLite)

Create a verified, SHA-256-labelled backup:

```bash
python -m scripts.db_backup --output-dir backups
```

Restore to a new database path (safe default refuses overwrites):

```bash
python -m scripts.db_restore backups/backup-file.sqlite3 ./restored.sqlite3
```

Use `--force` only when intentionally replacing an existing database. Stop the application before restoring its active database. The utility currently supports file-backed SQLite only.

## Tests
```bash
pytest -q
python -m compileall -q app tests
```

## Current limitations
- The valuation engine is a transparent heuristic with very-low confidence; it is not trained on completed sales.
- No live marketplace inventory or authenticated GoDaddy Auctions, Afternic, Sedo or Atom connector is enabled.
- No forecasting model, scheduled external market crawler, push notification delivery or native Android/Windows package is claimed complete.
- API connectors require verified official API access, eligibility, terms and least-privilege read-only credentials before implementation.
- Web dashboard currently assumes a trusted local deployment; authentication, user accounts and remote exposure hardening are still required before internet deployment.

See `docs/IMPLEMENTATION_SPEC.md`, `docs/OPERATIONS.md` and `docs/MARKETPLACE_ACCESS.md`.

## Optional local LLM commentary (Ollama)

The local model adapter is disabled by default. It accepts only `localhost` or loopback HTTP endpoints, sends a compact evidence summary (not raw source instructions), requests JSON output, validates the response schema, and labels all output advisory/unverified. Enable it only after installing Ollama on the same host and pulling a compatible model:

```bash
ollama pull qwen2.5:3b-instruct
```

Then set `LOCAL_LLM_ENABLED=true`, `OLLAMA_BASE_URL=http://127.0.0.1:11434`, and `OLLAMA_MODEL=qwen2.5:3b-instruct` in the server environment and restart the API. In Docker, `127.0.0.1` refers to the container; configure an Ollama service on the same private Docker network before enabling it. The adapter does not download models automatically and never performs marketplace or financial actions.


## Optional background market monitor

The separate worker is disabled by default and uses only GoDaddy's read-only availability check. Configure a read-only \`GODADDY_API_KEY\` in \`.env\`, set \`MARKET_MONITOR_ENABLED=true\`, then run:

\`\`\`bash
docker compose --profile monitor up -d --build
docker compose logs -f domain-sentinel-monitor
\`\`\`

The minimum polling interval is one hour; the default is six hours. It stores observations in the shared SQLite database and creates deduplicated manual-review alerts. It does not bid, buy, pay, transfer, or modify listings. No credentials means no marketplace request.

## Native Android client (in progress)

The Kotlin/Jetpack Compose client is in `android/`. It connects to the existing API over HTTPS, reads the portfolio, adds domains, and clearly displays paper-only mode. Plain HTTP is blocked by Android network policy. Configure the HTTPS base URL in the app. A debug APK is built by the Android CI job; it is unsigned and is not a Play Store/release artifact.

Build locally with JDK 17 and Gradle 8.9 or newer:

```bash
gradle -p android :app:assembleDebug
```

The current native client is an initial portfolio/API slice. Watchlists, valuation, evidence, alerts, authentication, offline sync, notification channels, release signing and automated device tests remain unfinished.
