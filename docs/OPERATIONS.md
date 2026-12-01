# Operations, permissions and notifications

## Permission model
Use least privilege. CI requires repository Contents: read only. It does not need repository write, Actions write, deployment, secrets, billing, marketplace, payment or domain-transfer permissions.

## Notifications
GitHub Actions emits workflow status and test summaries in the repository's Actions tab. Configure personal push/email notifications in GitHub account notification settings; this project cannot grant itself access to a user's device notification settings or send independent notifications without an explicitly configured provider and secret.

## Background execution

An optional standalone worker can poll active watchlist domains through the GoDaddy read-only availability endpoint. It is disabled by default and supports no bids, purchases, transfers or listing edits.

1. Copy \`.env.example\` to \`.env\`, set a read-only \`GODADDY_API_KEY\`, and protect the file (\`chmod 600 .env\`).
2. Set \`MARKET_MONITOR_ENABLED=true\` and \`MARKET_MONITOR_INTERVAL_SECONDS=21600\` (minimum one hour).
3. Start the API and worker with \`docker compose --profile monitor up -d --build\`.
4. Inspect worker output with \`docker compose logs -f domain-sentinel-monitor\`.

The worker shares the API's SQLite volume, saves timestamped observations, deduplicates threshold alerts and records audit events. Without credentials it makes no marketplace request. This is server/container background polling, not a push notification service; browser notifications still require the dashboard to remain open. Provider quotas and API entitlement must be confirmed before enabling polling.

## Financial safety
No payment, bid, purchase, ownership transfer, or live listing mutation is implemented. Keep ALLOW_LIVE_TRADING=false. Never add payment credentials to CI secrets for this project.

## Connector onboarding checklist
1. Confirm current official API documentation and account eligibility.
2. Confirm permitted use, rate limits, scopes and data retention.
3. Start with read-only credentials in a separate secret scope.
4. Test against sandbox or fixtures.
5. Store provenance and observed_at for every record.
6. Review security and legal requirements before enabling any write capability.

## Device notifications
- The dashboard requests browser notification permission only after the user presses Enable device alerts.
- When permission is granted, the open dashboard polls the in-app notification store every 60 seconds and can display new browser notifications.
- This is not background push: notifications are not delivered while the app/browser is closed. A push service, VAPID keys and an explicit provider setup would be required for that.
- The app never changes Android, Windows, browser, GitHub or email notification settings on the user's behalf.
- GitHub Actions run notifications remain controlled by the user's GitHub account notification settings.

## Optional local LLM commentary (Ollama)

The local model adapter is disabled by default. It accepts only `localhost` or loopback HTTP endpoints, sends a compact evidence summary (not raw source instructions), requests JSON output, validates the response schema, and labels all output advisory/unverified. Enable it only after installing Ollama on the same host and pulling a compatible model:

```bash
ollama pull qwen2.5:3b-instruct
```

Then set `LOCAL_LLM_ENABLED=true`, `OLLAMA_BASE_URL=http://127.0.0.1:11434`, and `OLLAMA_MODEL=qwen2.5:3b-instruct` in the server environment and restart the API. The current loopback-only adapter is intended for a native API process running on the same host as Ollama. A Dockerized API cannot reach a host Ollama service through `127.0.0.1`; container-network model hosting is not yet supported by this connector. The adapter does not download models automatically and never performs marketplace or financial actions.
