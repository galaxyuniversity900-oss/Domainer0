# FILE_INDEX.md

## Snapshot

- Repository: `galaxyuniversity900-oss/Domainer0`
- Branch: `feature/android-native-client`
- Snapshot commit before Round 2: `c7f3dced2db60c9d65b4cfd492498391561d165a`; Round 2 commits are recorded in Git history.
- Inventory method: GitHub recursive tree API; tree reported `truncated=false`.
- Provenance rule: `BASELINE-UNREVIEWED` means present in the inspected branch snapshot but not re-emitted in this round. It does not claim that the file is correct or tested. Files created/changed in this round are separately labeled `CHANGED`.

## Complete tracked-file inventory

| Path | Provenance |
|---|---|
| `CAPABILITIES.md` | CHANGED: records verified tool boundaries and execution limitations |
| `.dockerignore` | BASELINE-UNREVIEWED |
| `.env.example` | BASELINE-UNREVIEWED |
| `.github/workflows/ci.yml` | CHANGED: Android network tests, emulator-backed Compose UI tests, and APK assembly run in CI |
| `Dockerfile` | BASELINE-UNREVIEWED |
| `FILE_INDEX.md` | CHANGED: tracks files and round provenance |
| `README.md` | BASELINE-UNREVIEWED |
| `android/app/build.gradle.kts` | CHANGED: migrated to version catalog and added `:core:network` dependency |
| `android/app/proguard-rules.pro` | BASELINE-UNREVIEWED |
| `android/app/src/main/AndroidManifest.xml` | CHANGED: application label now resolves from localized resources |
| `android/core/network/build.gradle.kts` | CHANGED: Android library module build configuration |
| `android/core/network/src/main/java/com/domainsentinel/network/SentinelApi.kt` | CHANGED: extracted HTTPS API client and domain model |
| `android/core/network/src/test/java/com/domainsentinel/network/SentinelApiTest.kt` | CHANGED: MockWebServer API contract tests |
| `android/app/src/main/res/values/strings.xml` | CHANGED: English UI string resources |
| `android/app/src/main/res/values-ar/strings.xml` | CHANGED: Arabic UI string resources |
| `android/app/src/main/java/com/domainsentinel/app/MainActivity.kt` | CHANGED: lifecycle-aware screen observes ViewModel state and delegates actions |
| `android/app/src/main/java/com/domainsentinel/app/DomainRepository.kt` | CHANGED: repository interface and HTTPS implementation isolate API access |
| `android/app/src/main/java/com/domainsentinel/app/SentinelViewModel.kt` | CHANGED: StateFlow UI state, viewModelScope operations, cancellation handling |
| `android/app/src/androidTest/java/com/domainsentinel/app/SentinelScreenTest.kt` | CHANGED: Compose UI tests for refresh, blank-name validation, and add flow |
| `android/build.gradle.kts` | CHANGED: plugin aliases include Android library plugin |
| `android/gradle.properties` | BASELINE-UNREVIEWED |
| `android/HUMAN_RUNBOOK.md` | CHANGED: added host-side Android verification commands and unverified diagnostic hypotheses |
| `android/gradle/libs.versions.toml` | CHANGED: added library plugin, API tests, lifecycle, and Compose UI test dependencies |
| `android/settings.gradle.kts` | CHANGED: includes `:core:network`; centralized repositories retained |
| `app/__init__.py` | BASELINE-UNREVIEWED |
| `app/agent.py` | BASELINE-UNREVIEWED |
| `app/config.py` | BASELINE-UNREVIEWED |
| `app/connectors/__init__.py` | BASELINE-UNREVIEWED |
| `app/connectors/afternic.py` | BASELINE-UNREVIEWED |
| `app/connectors/base.py` | BASELINE-UNREVIEWED |
| `app/connectors/demo.py` | BASELINE-UNREVIEWED |
| `app/connectors/godaddy.py` | BASELINE-UNREVIEWED |
| `app/connectors/registry.py` | BASELINE-UNREVIEWED |
| `app/connectors/sedo.py` | BASELINE-UNREVIEWED |
| `app/db.py` | BASELINE-UNREVIEWED |
| `app/decision.py` | BASELINE-UNREVIEWED |
| `app/local_model.py` | BASELINE-UNREVIEWED |
| `app/main.py` | BASELINE-UNREVIEWED |
| `app/models.py` | BASELINE-UNREVIEWED |
| `app/valuation.py` | BASELINE-UNREVIEWED |
| `docker-compose.yml` | BASELINE-UNREVIEWED |
| `docs/IMPLEMENTATION_SPEC.md` | BASELINE-UNREVIEWED |
| `docs/MARKETPLACE_ACCESS.md` | BASELINE-UNREVIEWED |
| `docs/OPERATIONS.md` | BASELINE-UNREVIEWED |
| `pyproject.toml` | BASELINE-UNREVIEWED |
| `scripts/__init__.py` | BASELINE-UNREVIEWED |
| `scripts/db_backup.py` | BASELINE-UNREVIEWED |
| `scripts/db_restore.py` | BASELINE-UNREVIEWED |
| `scripts/market_monitor.py` | BASELINE-UNREVIEWED |
| `tests/test_api.py` | BASELINE-UNREVIEWED |
| `tests/test_backup.py` | BASELINE-UNREVIEWED |
| `web/__init__.py` | BASELINE-UNREVIEWED |
| `web/app.js` | BASELINE-UNREVIEWED |
| `web/icon.svg` | BASELINE-UNREVIEWED |
| `web/index.html` | BASELINE-UNREVIEWED |
| `web/manifest.webmanifest` | BASELINE-UNREVIEWED |
| `web/styles.css` | BASELINE-UNREVIEWED |
| `web/sw.js` | BASELINE-UNREVIEWED |
| `windows/ApiClient.cs` | BASELINE-UNREVIEWED |
| `windows/App.xaml` | BASELINE-UNREVIEWED |
| `windows/App.xaml.cs` | BASELINE-UNREVIEWED |
| `windows/DomainSentinel.csproj` | BASELINE-UNREVIEWED |
| `windows/MainWindow.xaml` | BASELINE-UNREVIEWED |
| `windows/MainWindow.xaml.cs` | BASELINE-UNREVIEWED |

Total tracked files in Round 1 snapshot: 52; Round 2 adds `android/gradle/libs.versions.toml`; Round 3 adds `android/HUMAN_RUNBOOK.md`; Round 4 adds the network module and two locale resource files; Round 5 adds the repository, ViewModel, and Compose UI test (current recursive tree inventory: 64). The current recursive tree must be checked before treating this count as verified.

## Scope of recorded rounds

Round 1 emitted capability documentation and the baseline inventory. Round 2 changed Android Gradle build configuration and this inventory: plugin/dependency versions were centralized in `android/gradle/libs.versions.toml`; the project remains a single `:app` module. Round 3 added `android/HUMAN_RUNBOOK.md` with ordered host-side verification commands and explicitly unverified diagnostic hypotheses. No app source files were changed in Round 3. Round 4 extracted the Android HTTP/API boundary into `:core:network`; the app now depends on that library. This is a deliberately small first module boundary, not a completed decomposition of all domain/data/UI responsibilities. Round 5 introduced a repository abstraction, lifecycle-aware ViewModel state, Compose UI tests, and emulator-backed CI execution. These changes are source-committed; CI verification for the Round 5 HEAD is pending.
