# DOMAIN SENTINEL — Android Human Verification Runbook

## Purpose and evidence boundary

This runbook records the first local-host verification required after the repository's Android CI build. It does not claim that a local build, emulator test, device installation, API connection, or production release has occurred.

Repository branch: `feature/android-native-client`

CI-verified commit: `3dcb51cefd61d8c4091f0fff1cdf1f7e6a8eb50e`

CI run: [46589800217](https://github.com/galaxyuniversity900-oss/Domainer0/actions/runs/46589800217)

The matching run completed successfully for:
- Python/API and container test job
- Android debug APK assembly and artifact upload
- Windows desktop build and publish

The Android artifact is an unsigned debug APK. It is not a signed release, Play Store package, or proof of installation on a physical device.

## Safety constraints

- Keep all marketplace integrations read-only or disabled.
- Do not enable bids, purchases, payments, ownership transfers, or live listing mutations.
- Do not add production credentials to command history, logs, screenshots, or this repository.
- Use a non-production API instance and synthetic/test domain names.
- Do not change application signing or publish a release as part of this runbook.

## Host prerequisites

- JDK 17 selected as the active Java runtime.
- Android SDK with platform 35, build-tools 35.0.0, and platform-tools.
- Gradle 8.9 available on PATH.
- Network access to the configured Google/Maven repositories.
- At least 6 GB free disk space is recommended for SDK and Gradle caches.

Check the host before building:

```bash
java -version
gradle --version
```

EXPECTED (unverified — first run will confirm): the Java runtime reports version 17.
EXPECTED (unverified — first run will confirm): Gradle reports version 8.9.

## Ordered verification commands

Run from the repository root. Stop at the first failed command and retain its complete output.

### 1. Confirm project task graph

```bash
gradle -p android :app:tasks --all
```

EXPECTED (unverified — first run will confirm): Gradle configures the Android project and lists tasks for the `:app` module.

### 2. Resolve compile classpath

```bash
gradle -p android :app:dependencies --configuration debugCompileClasspath
```

EXPECTED (unverified — first run will confirm): Gradle resolves the debug compile classpath without an unresolved plugin or dependency error.

### 3. Assemble the debug APK

```bash
gradle -p android :app:assembleDebug --no-daemon --stacktrace
```

EXPECTED (unverified — first run will confirm): Gradle reports `BUILD SUCCESSFUL`.
EXPECTED (unverified — first run will confirm): the APK exists at `android/app/build/outputs/apk/debug/app-debug.apk`.

### 4. Inspect APK metadata

```bash
apkanalyzer apk summary android/app/build/outputs/apk/debug/app-debug.apk
```

EXPECTED (unverified — first run will confirm): APK metadata identifies the application package as `com.domainsentinel.app.debug`.

### 5. Optional install-only smoke test on a disposable Android device

Only do this after the prior steps succeed and after confirming the selected device is not a production user's device.

```bash
adb devices
adb install -r android/app/build/outputs/apk/debug/app-debug.apk
adb shell monkey -p com.domainsentinel.app.debug 1
```

EXPECTED (unverified — first run will confirm): exactly the intended test device is listed as `device`.
EXPECTED (unverified — first run will confirm): adb reports `Success` for installation.
EXPECTED (unverified — first run will confirm): Android launches the app package without an immediate process crash.

This is an install/launch smoke test only. It does not verify API connectivity, data correctness, lifecycle behavior, accessibility, localization, or marketplace behavior.

## Ten likely failure classes to triage, in priority order

These are diagnostic hypotheses, not observed failures. Match the actual first error line before changing source.

1. **Wrong Java runtime** — Gradle/AGP rejects an unsupported JVM. Inspect `java -version` and `JAVA_HOME`; select JDK 17.
2. **Missing Android SDK platform/build tools** — SDK manager reports missing `platforms;android-35` or `build-tools;35.0.0`. Install the exact SDK components.
3. **Plugin repository/network failure** — Gradle cannot resolve AGP or Kotlin plugins. Check DNS/proxy/TLS and repository reachability; do not randomly change versions.
4. **Version-catalog alias mismatch** — Gradle reports an unknown `libs.plugins` or `libs.*` accessor. Compare the accessor with `android/gradle/libs.versions.toml`.
5. **Kotlin/Compose compiler incompatibility** — Kotlin or Compose compiler plugin fails during configuration/compilation. Keep Kotlin and Compose plugin versions aligned through the catalog.
6. **Android manifest/namespace mismatch** — manifest activity resolution or namespace compilation fails. Compare the manifest activity name and package declaration with the configured namespace.
7. **Missing release ProGuard file** — release task reports `proguard-rules.pro` missing. Verify the tracked file exists; do not disable minification to hide the missing input.
8. **Dependency download/metadata failure** — Maven artifact resolution fails. Preserve the exact coordinate and repository error; retry only after identifying a transient network cause.
9. **Kotlin source/API compile error** — compiler reports unresolved references, type mismatch, or unsupported API. Fix the first source error and rerun the same command.
10. **APK packaging/resource failure** — duplicate resources, manifest merge, or DEX packaging fails. Inspect the first merger/packager diagnostic and identify the conflicting input.

## Evidence to return

Provide:
- Full output of `java -version` and `gradle --version`.
- The first failing command, if any, with the complete error and stack trace.
- If build succeeds, the APK file size and SHA-256:
  - Linux/macOS: `sha256sum android/app/build/outputs/apk/debug/app-debug.apk`
  - Windows PowerShell: `Get-FileHash android/app/build/outputs/apk/debug/app-debug.apk -Algorithm SHA256`
- If the optional device smoke test is run, the output of `adb devices`, install, and launch commands. Redact device serials if sharing publicly.

Do not report a check as passed unless its command output is available.
